"""Offline tests for notify.py: log-offset parsing, timeout policy, toast policy.

No PowerShell is started and no child process is spawned. The Windows Toast call and
subprocess.run are replaced, so the assertions are about *when* a notification is
raised, which is the only part that can quietly go wrong: a false alarm on every empty
poll is exactly what makes a notification wrapper get muted for good.
"""

import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import notify  # noqa: E402  (path must be set up first)


def log_line(payload, stamp="2026-12-08 00:05:00"):
    return "[%s] %s\n" % (stamp, json.dumps(payload, ensure_ascii=False))


class FakeChild:
    """Stands in for subprocess.run: optionally appends one log line, returns an rc."""

    def __init__(self, entry=None, returncode=0, raises=None):
        self.entry = entry
        self.returncode = returncode
        self.raises = raises
        self.calls = []

    def __call__(self, cmd, cwd=None, timeout=None):
        self.calls.append({"cmd": cmd, "timeout": timeout})
        if self.raises is not None:
            raise self.raises
        if self.entry is not None:
            with open(notify.LOG, "a", encoding="utf-8") as f:
                f.write(log_line(self.entry))
        return types.SimpleNamespace(returncode=self.returncode)


class NotifyTimeoutTests(unittest.TestCase):
    def test_signin_gets_more_time_than_the_poll(self):
        # 签到预算 420 秒、轮询预算 180（上限 240），超时必须跟着走，
        # 否则签到会在 notify 这一层被提前掐死并误报「需处理」。
        self.assertEqual(notify._timeout_for("silent"), 480)
        self.assertEqual(notify._timeout_for("auto"), 480)
        self.assertEqual(notify._timeout_for("silent-poll"), 260)
        self.assertEqual(notify._timeout_for("silent-growth"), 260)

    def test_unknown_action_falls_back_to_the_default(self):
        self.assertEqual(notify._timeout_for("whatever"), notify.DEFAULT_TIMEOUT)

    def test_environment_can_override_but_garbage_is_ignored(self):
        with mock.patch.dict(os.environ, {"WB_NOTIFY_TIMEOUT": "123"}):
            self.assertEqual(notify._timeout_for("silent"), 123)
        for bad in ("abc", "0", "-5", "99999"):
            with self.subTest(value=bad), \
                    mock.patch.dict(os.environ, {"WB_NOTIFY_TIMEOUT": bad}):
                self.assertEqual(notify._timeout_for("silent"), 480)

    def test_timeout_is_passed_to_the_child(self):
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "signin.log"
            log.touch()
            child = FakeChild({"result": "ALREADY"})
            with mock.patch.object(notify, "LOG", str(log)), \
                    mock.patch.object(notify.subprocess, "run", child), \
                    mock.patch.object(notify, "_toast") as toast:
                notify.main(["签到", "signin.py", "silent"])
            self.assertEqual(child.calls[0]["timeout"], 480)
            self.assertEqual(toast.call_count, 0)


class LogOffsetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.log = Path(self.temp.name) / "signin.log"
        self.log.touch()
        self.saved = notify.LOG
        notify.LOG = str(self.log)

    def tearDown(self):
        notify.LOG = self.saved
        self.temp.cleanup()

    def test_only_lines_after_the_offset_are_read(self):
        self.log.write_text(log_line({"result": "ALREADY"}), encoding="utf-8")
        offset = notify._log_size()
        with open(self.log, "a", encoding="utf-8") as f:
            f.write(log_line({"result": "CLAIMED"}))
        entries = notify._read_new(offset)
        self.assertEqual([e["result"] for e in entries], ["CLAIMED"])

    def test_non_json_and_blank_lines_are_skipped(self):
        self.log.write_text(
            "noise without the bracket marker\n"
            "\n"
            "[2026-12-08 00:05:00] {not json\n"
            + log_line({"result": "LIT"}), encoding="utf-8")
        self.assertEqual([e["result"] for e in notify._read_new(0)], ["LIT"])

    def test_missing_file_reads_as_empty(self):
        notify.LOG = str(Path(self.temp.name) / "absent.log")
        self.assertEqual(notify._read_new(0), [])
        self.assertEqual(notify._log_size(), 0)


class ToastPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.log = Path(self.temp.name) / "signin.log"
        self.log.touch()
        self.saved = notify.LOG
        notify.LOG = str(self.log)

    def tearDown(self):
        notify.LOG = self.saved
        self.temp.cleanup()

    def run_notify(self, entry=None, returncode=0, extra=(), raises=None):
        child = FakeChild(entry, returncode, raises)
        with mock.patch.object(notify.subprocess, "run", child), \
                mock.patch.object(notify, "_toast") as toast:
            rc = notify.main(["签到", "signin.py", "silent"] + list(extra))
        return rc, toast

    def test_idempotent_skip_stays_silent(self):
        # ALREADY + 退出码 0 = 今天本来就没事可做，弹出来只会训练用户忽略通知。
        rc, toast = self.run_notify({"result": "ALREADY", "report": "今日已签过"})
        self.assertEqual(rc, 0)
        self.assertEqual(toast.call_count, 0)

    def test_real_action_is_reported(self):
        rc, toast = self.run_notify({"result": "CLAIMED", "report": "成功领取 100 积分"})
        self.assertEqual(rc, 0)
        toast.assert_called_once()
        title, message = toast.call_args[0]
        self.assertIn("签到", title)
        self.assertNotIn("异常", title)
        self.assertEqual(message, "成功领取 100 积分")

    def test_needs_attention_is_flagged_in_the_title(self):
        rc, toast = self.run_notify({"result": "AUTH_REJECTED",
                                     "needs_attention": True,
                                     "report": "客户端登录态被拒绝"})
        self.assertEqual(rc, 0)
        title, message = toast.call_args[0]
        self.assertIn("异常", title)
        self.assertTrue(message.startswith("【需处理】"))

    def test_nonzero_exit_code_counts_as_abnormal(self):
        rc, toast = self.run_notify({"result": "CLAIMED", "report": "领取成功"}, returncode=1)
        self.assertEqual(rc, 1)
        self.assertIn("异常", toast.call_args[0][0])

    def test_empty_poll_writes_nothing_and_stays_silent(self):
        # silent-poll 空跑不落盘；这不是错误，否则一天 6 轮全是假警报。
        rc, toast = self.run_notify(None, returncode=0)
        self.assertEqual(rc, 0)
        self.assertEqual(toast.call_count, 0)

    def test_child_crash_without_a_log_line_is_reported(self):
        rc, toast = self.run_notify(None, returncode=2)
        self.assertEqual(rc, 2)
        title, message = toast.call_args[0]
        self.assertIn("异常", title)
        self.assertIn("退出码 2", message)

    def test_timeout_is_reported_as_124(self):
        rc, toast = self.run_notify(None, raises=notify.subprocess.TimeoutExpired("x", 1))
        self.assertEqual(rc, 124)
        self.assertIn("退出码 124", toast.call_args[0][1])

    def test_always_flag_reports_even_when_nothing_happened(self):
        rc, toast = self.run_notify({"result": "ALREADY", "report": "今日已签过"},
                                    extra=["--always"])
        self.assertEqual(rc, 0)
        self.assertEqual(toast.call_count, 1)

    def test_missing_arguments_print_usage(self):
        with mock.patch("builtins.print") as fake_print:
            self.assertEqual(notify.main(["only-one"]), 2)
        self.assertTrue(fake_print.called)


if __name__ == "__main__":
    unittest.main()
