"""并发撞车：运行级跨进程锁，以及服务端「请求处理中」的领取回执。

签到任务与轮询任务可能同时补跑。服务端以 429「请求处理中，请勿重复操作」拒绝
重复领取。测试另外验证成长中心返回 403 时记录拒绝步骤。用例使用临时目录和模拟响应。
"""

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import signin


IN_FLIGHT = {"code": 10001, "msg": "请求处理中，请勿重复操作", "requestId": "synthetic"}
NOT_CHECKED = {"code": 0, "data": {"active": True, "today_checked_in": False}}
CHECKED = {"code": 0, "data": {"active": True, "today_checked_in": True,
                               "streak_days": 64, "total_credits": 6400}}


class IsolatedTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.log_path = Path(self.temp.name) / "signin.log"
        self.environment = patch.dict(os.environ, {
            "WORKBUDDY_ACCOUNTS_DIR": str(Path(self.temp.name) / "accounts"),
            "WORKBUDDY_SIGNIN_LOG": str(self.log_path),
            "WORKBUDDY_BUDGET_SECONDS": "",
            "WORKBUDDY_SERVERCHAN_SENDKEY": "",
            "WORKBUDDY_FEISHU_WEBHOOK": "",
            "WORKBUDDY_FEISHU_SECRET": "",
            "WORKBUDDY_ENV_FILE": str(Path(self.temp.name) / ".env"),
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        signin._start_budget()

    def write_session(self, uid):
        path = Path(self.temp.name) / (uid + ".info")
        path.write_text(json.dumps({
            "auth": {"accessToken": "synthetic-token", "endpoint": "https://test.invalid"},
            "account": {"uid": uid},
        }), encoding="utf-8")
        return path

    def last_log_row(self):
        line = self.log_path.read_text(encoding="utf-8").splitlines()[-1]
        return json.loads(line.split("] ", 1)[1])

    def replies(self, *items):
        queue = list(items)

        def fake_post(url, headers, payload=None, **kwargs):
            self.assertTrue(queue, "意外的额外请求：%s" % url)
            return queue.pop(0)

        return fake_post


class RunLockTests(IsolatedTestCase):
    def test_lock_is_exclusive_across_threads(self):
        acquired = []

        def worker():
            with signin._run_lock(timeout=5) as got:
                acquired.append(got)

        with signin._run_lock():
            thread = threading.Thread(target=worker)
            thread.start()
            time.sleep(0.2)
            self.assertEqual(acquired, [])
        thread.join(5)
        self.assertEqual(acquired, [True])

    def test_wait_timeout_yields_false_instead_of_blocking_forever(self):
        with signin._run_lock():
            started = time.monotonic()
            with signin._run_lock(timeout=0.2) as got:
                self.assertFalse(got)
            self.assertLess(time.monotonic() - started, 5)

    def test_lock_is_released_so_the_next_round_runs(self):
        with signin._run_lock():
            pass
        with patch.object(signin, "_run_accounts", return_value=0) as run:
            self.assertEqual(signin._run("silent-poll"), 0)
        run.assert_called_once()

    def test_unwritable_lock_directory_does_not_block_signin(self):
        # 锁只是辅助设施：建不起来时必须放行，不能让签到因为一把锁彻底跑不了。
        with patch.dict(os.environ, {"WORKBUDDY_ACCOUNTS_DIR": str(Path(self.temp.name) / "file")}):
            Path(self.temp.name, "file").write_text("not a directory", encoding="utf-8")
            with signin._run_lock(timeout=0.2) as got:
                self.assertTrue(got)

    def test_poll_skips_silently_while_another_instance_runs(self):
        with signin._run_lock(), patch.object(signin, "RUN_LOCK_TIMEOUT", 0.2), \
                patch.object(signin, "_run_accounts") as run, \
                patch.object(signin, "emit") as emit:
            self.assertEqual(signin._run("silent-poll"), 0)
        run.assert_not_called()
        emit.assert_not_called()

    def test_daily_run_reports_skipped_without_claiming_failure(self):
        with signin._run_lock(), patch.object(signin, "RUN_LOCK_TIMEOUT", 0.2), \
                patch.object(signin, "_run_accounts") as run, \
                patch.object(signin, "emit") as emit:
            self.assertEqual(signin._run("silent"), 0)
        run.assert_not_called()
        out = emit.call_args[0][0]
        self.assertEqual(out["result"], "SKIPPED")
        self.assertFalse(out["needs_attention"])
        self.assertNotIn("update_hint", out)

    def test_readonly_commands_are_not_queued_behind_a_running_task(self):
        with signin._run_lock(), patch.object(signin, "RUN_LOCK_TIMEOUT", 0.2), \
                patch.object(signin, "_run_accounts", return_value=0) as run:
            self.assertEqual(signin._run("status"), 0)
        run.assert_called_once()

    def test_real_second_process_skips_and_does_not_claim(self):
        # 真正的故障是跨进程的：两个计划任务同一秒启动。这里用一个真实子进程持锁，
        # 确认父进程的轮询不会并发打接口，也不会把跳过记成失败。
        child = (
            "import sys, signin\n"
            "with signin._run_lock():\n"
            " print('locked', flush=True)\n"
            " sys.stdin.read()\n"
        )
        proc = subprocess.Popen([sys.executable, "-c", child],
                                cwd=Path(signin.__file__).parent,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(proc.stdout.readline().strip(), "locked")
            with patch.object(signin, "RUN_LOCK_TIMEOUT", 0.5), \
                    patch.object(signin, "_run_accounts") as run, \
                    patch.object(signin, "post") as post:
                self.assertEqual(signin._run("silent-poll"), 0)
            run.assert_not_called()
            post.assert_not_called()
        finally:
            proc.stdin.close()
            proc.wait(timeout=10)
            errors = proc.stderr.read()
            proc.stdout.close()
            proc.stderr.close()
        self.assertEqual(proc.returncode, 0, errors)
        # 子进程退出后锁随句柄释放，下一轮照常跑。
        with patch.object(signin, "_run_accounts", return_value=0) as run:
            self.assertEqual(signin._run("silent-poll"), 0)
        run.assert_called_once()


class ClaimInFlightTests(IsolatedTestCase):
    def test_only_429_with_the_in_flight_message_counts(self):
        cases = (
            ((429, IN_FLIGHT), True),
            ((429, {"code": 10001, "msg": "请求处理中"}), True),
            # 业务码同为 10001，但 400 是"今天已签到"，不是并发保护
            ((400, {"code": 10001, "msg": "今天已签到，请明天再来"}), False),
            ((200, IN_FLIGHT), False),
            ((429, {"code": 10001, "msg": "too many requests"}), False),
            ((429, {"code": 99999, "msg": IN_FLIGHT["msg"]}), False),
            ((429, {"msg": IN_FLIGHT["msg"]}), False),
            ((429, {"code": 10001, "msg": "请求处理中提示已失效，访问过频"}), False),
            ((429, {"code": 10001}), False),
            ((429, None), False),
            ((429, {"raw": "<html>gateway</html>"}), False),
        )
        for (code, body), expected in cases:
            with self.subTest(code=code, body=body):
                self.assertEqual(signin._is_claim_in_flight(code, body), expected)

    def test_in_flight_claim_that_landed_is_reported_as_already(self):
        with patch.object(signin, "post", side_effect=self.replies(
                (200, NOT_CHECKED), (429, IN_FLIGHT), (200, CHECKED))), \
                patch.object(signin, "CLAIM_IN_FLIGHT_WAIT", 0):
            code, out = signin.run_auto({}, "https://test.invalid")
        self.assertEqual((code, out["result"]), (0, "ALREADY"))
        self.assertEqual(out["streak_days"], 64)

    def test_in_flight_claim_still_pending_is_deferred_not_failed(self):
        with patch.object(signin, "post", side_effect=self.replies(
                (200, NOT_CHECKED), (429, IN_FLIGHT), (200, NOT_CHECKED))), \
                patch.object(signin, "CLAIM_IN_FLIGHT_WAIT", 0):
            code, out = signin.run_auto({}, "https://test.invalid")
        self.assertEqual((code, out["result"]), (0, "DEFERRED"))
        self.assertEqual(out["http"], 429)

    def test_status_failures_before_claim_report_signin_skipped(self):
        cases = (
            ((signin.CODE_BUDGET_OUT, {}), "TIMEOUT"),
            ((signin.CODE_NO_NETWORK, {"error": "offline"}), "NETWORK"),
        )
        for reply, expected in cases:
            with self.subTest(reply=reply), \
                    patch.object(signin, "post", return_value=reply) as post:
                code, out = signin.run_auto({}, "https://test.invalid")
                self.assertEqual((code, out["result"], out["step"]), (1, expected, "查签到状态"))
                self.assertIn("签到跳过", out["report"])
                self.assertNotIn("领取请求已提交", out["report"])
                post.assert_called_once()

    def test_recheck_failures_are_reported_as_failures(self):
        cases = (
            ((401, {}), "AUTH_REJECTED"),
            ((403, {}), "FORBIDDEN"),
            ((503, {"msg": "service unavailable"}), "ERROR"),
            ((signin.CODE_NO_NETWORK, {"error": "offline"}), "NETWORK"),
            ((signin.CODE_BUDGET_OUT, {}), "TIMEOUT"),
            ((200, {"code": 0}), "UNKNOWN"),
        )
        for reply, expected in cases:
            with self.subTest(reply=reply), \
                    patch.object(signin, "post", side_effect=self.replies(
                        (200, NOT_CHECKED), (429, IN_FLIGHT), reply)), \
                    patch.object(signin, "CLAIM_IN_FLIGHT_WAIT", 0):
                code, out = signin.run_auto({}, "https://test.invalid")
                self.assertEqual((code, out["result"]), (1, expected))
                self.assertEqual(out["step"], "回查签到状态")
                self.assertEqual(out["claim_http"], 429)
                if expected in ("NETWORK", "TIMEOUT"):
                    self.assertIn("领取请求已提交", out["report"])
                    self.assertNotIn("签到跳过", out["report"])

    def test_recheck_wait_respects_remaining_budget(self):
        with patch.dict(os.environ, {"WORKBUDDY_BUDGET_SECONDS": "2"}), \
                patch.object(signin, "post", side_effect=self.replies(
                    (200, NOT_CHECKED), (429, IN_FLIGHT))) as post, \
                patch.object(signin.time, "sleep") as sleep:
            signin._start_budget()
            code, out = signin.run_auto({}, "https://test.invalid")
        self.assertEqual((code, out["result"]), (1, "TIMEOUT"))
        self.assertEqual(out["step"], "回查签到状态")
        self.assertIn("领取请求已提交", out["report"])
        self.assertIn("回查", out["report"])
        self.assertEqual(post.call_count, 2)
        sleep.assert_not_called()

    def test_recheck_auth_failure_stops_daily_work(self):
        with patch.object(signin, "post", side_effect=self.replies(
                (200, NOT_CHECKED), (429, IN_FLIGHT), (403, {}))), \
                patch.object(signin, "get", return_value=(signin.CODE_BUDGET_OUT, {})) as get, \
                patch.object(signin, "CLAIM_IN_FLIGHT_WAIT", 0):
            code, out, _ = signin.run_daily({}, "https://test.invalid")
        self.assertEqual((code, out["result"], out["http"]), (1, "FORBIDDEN", 403))
        self.assertTrue(out["needs_attention"])
        get.assert_not_called()

    def test_manual_commands_keep_raw_receipt_and_report_recheck(self):
        auth_file = self.write_session("client")
        cases = (
            ("claim", (200, CHECKED), 0, "ALREADY"),
            ("all", (200, NOT_CHECKED), 0, "DEFERRED"),
            ("claim", (403, {}), 1, "FORBIDDEN"),
        )
        for action, reply, expected_exit, expected_result in cases:
            with self.subTest(action=action, reply=reply):
                responses = [(429, IN_FLIGHT), reply]
                if action == "all":
                    responses.insert(0, (200, NOT_CHECKED))
                with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": str(auth_file)}), \
                        patch.object(signin, "post", side_effect=self.replies(*responses)) as post, \
                        patch.object(signin, "CLAIM_IN_FLIGHT_WAIT", 0), \
                        redirect_stdout(io.StringIO()) as stdout:
                    code = signin.main([action])
                steps = [json.loads(line) for line in stdout.getvalue().splitlines()]
                out = steps[-1]
                self.assertEqual(code, expected_exit)
                self.assertEqual(out["step"], "claim")
                self.assertEqual((out["http"], out["body"]), (429, IN_FLIGHT))
                self.assertEqual(out["recheck"]["result"], expected_result)
                self.assertEqual(out["needs_attention"], expected_exit != 0)
                self.assertEqual(post.call_count, len(responses))
                if expected_exit:
                    self.assertEqual(out["recheck"]["http"], 403)
                    self.assertEqual(out["recheck"]["step"], "回查签到状态")

    def test_real_rate_limit_is_still_an_error(self):
        with patch.object(signin, "post", side_effect=self.replies(
                (200, NOT_CHECKED), (429, {"code": 10001, "msg": "too many requests"}))):
            code, out = signin.run_auto({}, "https://test.invalid")
        self.assertEqual((code, out["result"]), (1, "ERROR"))
        self.assertIn("too many requests", out["report"])

    def test_deferred_round_does_not_raise_attention(self):
        deferred = 0, {"result": "DEFERRED", "report": "服务端正在处理同一笔领取"}
        idle = 0, {"result": "GROWTH", "report": "空跑", "idle": True, "credits_gained": 0}
        with patch.object(signin, "run_auto", return_value=deferred), \
                patch.object(signin, "run_growth", return_value=idle):
            code, out, quiet = signin.run_daily({}, "https://test.invalid")
        self.assertEqual(code, 0)
        self.assertFalse(out["needs_attention"])
        self.assertFalse(quiet)


class ForbiddenStepTests(IsolatedTestCase):
    def test_growth_forbidden_names_the_rejected_step(self):
        with patch.object(signin, "get", return_value=(403, {})), \
                patch.object(signin, "post") as post:
            code, out = signin.run_growth({}, "https://test.invalid")
        self.assertEqual((code, out["result"]), (1, "FORBIDDEN"))
        self.assertEqual(out["step"], "查旅行状态")
        self.assertIn("查旅行状态", out["report"])
        post.assert_not_called()

    def test_daily_log_keeps_growth_step_and_claimed_credit(self):
        auth_file = self.write_session("client")
        with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": str(auth_file)}), \
                patch.object(signin, "post", side_effect=self.replies(
                    (200, NOT_CHECKED), (200, {"credit": 100}), (200, CHECKED))), \
                patch.object(signin, "get", return_value=(403, {})):
            with patch.object(signin.urllib.request, "urlopen") as notify:
                code = signin.main(["silent"])
            notify.assert_not_called()
        out = self.last_log_row()
        self.assertEqual((code, out["result"], out["credit"]), (1, "CLAIMED", 100))
        self.assertEqual(out["growth_result"], "FORBIDDEN")
        self.assertEqual(out["growth_step"], "查旅行状态")
        self.assertTrue(out["needs_attention"])

    def test_multi_account_log_keeps_signin_and_growth_steps(self):
        for uid in ("signin-denied", "growth-denied"):
            signin.bind_account(uid, str(self.write_session(uid)))

        def fake_post(url, headers, payload=None, **kwargs):
            self.assertTrue(url.endswith("/checkin-activity-status"))
            if headers["X-User-Id"] == "signin-denied":
                return 403, {}
            return 200, CHECKED

        with patch.object(signin, "post", side_effect=fake_post), \
                patch.object(signin, "get", return_value=(403, {})):
            code = signin.main(["silent-poll"])
        out = self.last_log_row()
        self.assertEqual((code, out["result"]), (1, "ALL"))
        rows = {row["account"]: row for row in out["accounts"]}
        self.assertEqual(rows["signin-denied"]["step"], "查签到状态")
        self.assertEqual(rows["growth-denied"]["growth_step"], "查旅行状态")

    def test_step_is_optional_and_keeps_the_original_report(self):
        plain = signin._auth_failure(403)
        self.assertNotIn("step", plain)
        self.assertTrue(plain["report"].startswith("服务端拒绝此操作"))
        labelled = signin._auth_failure(401, "领取每日积分")
        self.assertEqual(labelled["result"], "AUTH_REJECTED")
        self.assertTrue(labelled["report"].startswith("领取每日积分："))

    def test_claim_rejection_names_the_step(self):
        with patch.object(signin, "post", side_effect=self.replies(
                (200, NOT_CHECKED), (403, {}))):
            code, out = signin.run_auto({}, "https://test.invalid")
        self.assertEqual((code, out["result"]), (1, "FORBIDDEN"))
        self.assertEqual(out["step"], "领取每日积分")


if __name__ == "__main__":
    unittest.main()
