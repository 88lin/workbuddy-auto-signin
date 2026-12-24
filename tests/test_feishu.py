"""Feishu custom bot daily reports: mocked HTTP only, no real credentials or pushes."""

import base64
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import signin


class Response:
    def __init__(self, body=b'{"code":0}', status=200):
        self.body = body
        self.status = status

    def read(self, limit):
        return self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FeishuTests(unittest.TestCase):
    WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/00000000-0000-0000-0000-000000000000"
    SECRET = "synthetic-feishu-secret"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.log = Path(self.temp.name) / "signin.log"
        environment = patch.dict(os.environ, {
            "WORKBUDDY_SERVERCHAN_SENDKEY": "",
            "WORKBUDDY_ENV_FILE": str(Path(self.temp.name) / ".env"),
            "WORKBUDDY_FEISHU_WEBHOOK": "",
            "WORKBUDDY_FEISHU_SECRET": "",
            "WORKBUDDY_SIGNIN_LOG": str(self.log),
            "WORKBUDDY_BUDGET_SECONDS": "",
        })
        environment.start()
        self.addCleanup(environment.stop)
        sensitive = patch.object(signin, "_sensitive_values", set())
        sensitive.start()
        self.addCleanup(sensitive.stop)
        self.http = patch.object(signin.urllib.request, "urlopen", return_value=Response())
        self.urlopen = self.http.start()
        self.addCleanup(self.http.stop)

    def emit(self, out=None, action="silent"):
        out = out or {"result": "CLAIMED", "report": "成功领取 100 积分"}
        with patch("sys.stdout", io.StringIO()) as stdout:
            signin.emit(out, action)
        return stdout.getvalue()

    def last_log(self):
        line = self.log.read_text(encoding="utf-8").splitlines()[-1]
        return json.loads(line.split("] ", 1)[1])

    def test_disabled_by_default_keeps_original_output(self):
        self.emit()
        self.urlopen.assert_not_called()
        self.assertNotIn("notification_warning", self.last_log())

    def test_redaction_preserves_json_structure_on_stdout_and_in_log(self):
        for secret in ("1", "false", "null", "report", '"'):
            with self.subTest(secret=secret):
                os.environ["WORKBUDDY_FEISHU_SECRET"] = secret
                out = {"result": "OK", "report": secret, "credits_gained": 100,
                       "details": [False, None, {"message": secret}]}
                stdout = self.emit(out, action="status")
                self.emit(out)
                for row in (json.loads(stdout), self.last_log()):
                    self.assertEqual(row["credits_gained"], 100)
                    self.assertIs(row["needs_attention"], False)
                    self.assertEqual(row["details"], [False, None, {"message": "[REDACTED]"}])
                    self.assertEqual(row["report"], "[REDACTED]")
                self.assertEqual(out["details"][2]["message"], secret)
        self.urlopen.assert_not_called()

    def test_old_notification_settings_do_not_change_later_output(self):
        os.environ["WORKBUDDY_FEISHU_SECRET"] = "old-value"
        self.emit(action="status")
        os.environ["WORKBUDDY_FEISHU_SECRET"] = ""
        output = self.emit({"report": "old-value"}, action="status")
        self.assertEqual(json.loads(output)["report"], "old-value")

    def test_sends_only_redacted_report_without_auth_headers(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        signin._sensitive_values.add("synthetic-access-token")
        self.emit({
            "result": "CLAIMED",
            "report": "已领取，synthetic-access-token，" + self.WEBHOOK,
            "claim_body": {"private": "must-not-be-forwarded"},
        })
        request = self.urlopen.call_args.args[0]
        self.assertEqual(request.full_url, self.WEBHOOK)
        self.assertEqual(self.urlopen.call_args.kwargs["timeout"], 5)
        payload = json.loads(request.data)
        self.assertEqual(payload["msg_type"], "text")
        self.assertIn("已领取", payload["content"]["text"])
        self.assertEqual(payload["content"]["text"].count("[REDACTED]"), 2)
        self.assertNotIn("must-not-be-forwarded", request.data.decode("utf-8"))
        self.assertNotIn("authorization", {key.lower() for key, _ in request.header_items()})
        self.assertNotIn(self.WEBHOOK, self.log.read_text(encoding="utf-8"))
        self.assertNotIn("synthetic-access-token", self.log.read_text(encoding="utf-8"))

    def test_secret_adds_timestamp_and_signature(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        os.environ["WORKBUDDY_FEISHU_SECRET"] = self.SECRET
        with patch.object(signin.time, "time", return_value=1797916800.5):
            self.emit()
        request = self.urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload["timestamp"], "1797916800")
        expected = base64.b64encode(hmac.new(
            ("1797916800\n" + self.SECRET).encode("utf-8"), digestmod=hashlib.sha256).digest()
        ).decode("utf-8")
        self.assertEqual(payload["sign"], expected)
        self.assertNotIn(self.SECRET, request.data.decode("utf-8"))
        self.assertNotIn(self.SECRET, self.log.read_text(encoding="utf-8"))
        self.assertNotIn("notification_warning", self.last_log())

    def test_lark_webhook_and_status_code_response_are_accepted(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = (
            "https://open.larksuite.com/open-apis/bot/v2/hook/00000000-0000-0000-0000-000000000000")
        self.urlopen.return_value = Response(b'{"StatusCode":0,"StatusMessage":"success"}')
        self.emit()
        self.urlopen.assert_called_once()
        self.assertNotIn("notification_warning", self.last_log())

    def test_invalid_webhook_warns_without_requesting_or_exposing_it(self):
        invalid = [
            "http://open.feishu.cn/open-apis/bot/v2/hook/x",
            "https://evil.example/open-apis/bot/v2/hook/x",
            "https://open.feishu.cn/open-apis/bot/v2/hook/",
            "https://open.feishu.cn/other/path",
            "https://open.feishu.cn/open-apis/bot/v2/hook/x?debug=1",
            "https://open.feishu.cn/open-apis/bot/v2/hook/x\nInjected: 1",
            "https://open.feishu.cn/open-apis/bot/v2/hook/" + "x" * 600,
        ]
        for webhook in invalid:
            with self.subTest(webhook=webhook):
                os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = webhook
                self.emit({"result": "CLAIMED", "report": "ok"})
                self.urlopen.assert_not_called()
                self.assertIn("notification_warning", self.last_log())
                self.assertNotIn(webhook, self.log.read_text(encoding="utf-8"))

    def test_invalid_secret_warns_without_requesting_or_exposing_it(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        for secret in ("bad\nsecret", "s" * 300):
            with self.subTest(secret=secret[:20]):
                os.environ["WORKBUDDY_FEISHU_SECRET"] = secret
                self.emit({"result": "CLAIMED", "report": "ok"})
                self.urlopen.assert_not_called()
                self.assertIn("notification_warning", self.last_log())
                self.assertNotIn(secret, self.log.read_text(encoding="utf-8"))

    def test_missing_or_non_string_report_does_not_send(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        for value in (None, "", "  ", {"raw": "data"}):
            with self.subTest(value=value):
                self.emit({"result": "CLAIMED", "report": value})
        self.urlopen.assert_not_called()

    def test_only_daily_commands_push(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        for action in ("status", "claim", "all", "doctor", "accounts", "bind", "use",
                       "unbind", "help", "growth", "silent-poll", "silent-growth"):
            with self.subTest(action=action):
                self.emit(action=action)
        self.urlopen.assert_not_called()
        self.emit(action="auto")
        self.emit(action="silent")
        self.assertEqual(self.urlopen.call_count, 2)

    def test_bad_http_or_business_response_is_not_reported_as_success(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        for body, status in ((b'{"code":0}', 503), (b'{"code":1}', 200),
                             (b'{"code":false}', 200), (b'{"code":"0"}', 200),
                             (b'{"StatusCode":1}', 200), (b'{}', 200), (b'[]', 200),
                             (b'not json', 200)):
            with self.subTest(body=body, status=status):
                self.urlopen.return_value = Response(body, status)
                self.emit()
                self.assertIn("notification_warning", self.last_log())
                self.assertEqual(self.last_log()["result"], "CLAIMED")
                self.assertFalse(self.last_log()["needs_attention"])

    def test_push_failure_is_safe_and_not_retried(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        os.environ["WORKBUDDY_FEISHU_SECRET"] = self.SECRET
        self.urlopen.side_effect = OSError("private URL " + self.WEBHOOK + " " + self.SECRET)
        out = {"result": "CLAIMED", "report": "claimed"}
        self.emit(out)
        self.assertEqual(self.urlopen.call_count, 1)
        self.assertNotIn("notification_warning", out)
        logged = self.last_log()
        self.assertIn("notification_warning", logged)
        self.assertNotIn(self.WEBHOOK, json.dumps(logged))
        self.assertNotIn(self.SECRET, json.dumps(logged))
        self.assertFalse(logged["needs_attention"])

    def test_serverchan_and_feishu_can_both_be_configured(self):
        os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"] = "SCT123synthetic-secret"
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        self.emit()
        urls = [call.args[0].full_url for call in self.urlopen.call_args_list]
        self.assertEqual(len(urls), 2)
        self.assertIn(self.WEBHOOK, urls)
        self.assertIn("https://sctapi.ftqq.com/SCT123synthetic-secret.send", urls)
        self.assertNotIn("notification_warning", self.last_log())

    def test_all_notification_credentials_are_redacted_for_both_channels(self):
        key = "SCTsynthetic-key"
        os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"] = key
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        os.environ["WORKBUDDY_FEISHU_SECRET"] = self.SECRET
        report = " ".join((key, self.WEBHOOK, self.SECRET))
        self.emit({"result": "CLAIMED", "report": report})
        serverchan, feishu = [json.loads(call.args[0].data)
                              for call in self.urlopen.call_args_list]
        self.assertEqual(serverchan["desp"], "[REDACTED] " * 2 + "[REDACTED]")
        self.assertEqual(feishu["content"]["text"],
                         "WorkBuddy 每日签到\n" + serverchan["desp"])
        self.assertEqual(self.last_log()["report"], serverchan["desp"])

    def test_credentials_are_redacted_even_without_notification(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        os.environ["WORKBUDDY_FEISHU_SECRET"] = self.SECRET
        os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"] = "SCTsynthetic-key"
        report = " ".join(("SCTsynthetic-key", self.WEBHOOK, self.SECRET))
        output = self.emit({"result": "CLAIMED", "report": report}, action="doctor")
        self.urlopen.assert_not_called()
        self.assertEqual(json.loads(output)["report"], "[REDACTED] " * 2 + "[REDACTED]")

    def test_failures_from_both_channels_are_combined(self):
        os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"] = "SCT123synthetic-secret"
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        self.urlopen.side_effect = OSError("offline")
        self.emit()
        warning = self.last_log()["notification_warning"]
        self.assertIn("Server酱", warning)
        self.assertIn("飞书", warning)

    def test_main_preserves_business_exit_code_when_push_fails(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        self.urlopen.side_effect = OSError("offline")
        with patch.object(signin, "credential_plan",
                          return_value=([(None, "synthetic.info", None)], [])), \
                patch.object(signin, "_record_account_run"), \
                patch.object(signin, "_run_one_account") as run:
            for code, result in ((0, "CLAIMED"), (1, "NETWORK")):
                with self.subTest(code=code):
                    run.return_value = (code, {"result": result, "report": "primary result",
                                              "needs_attention": code != 0}, False, [])
                    self.assertEqual(signin.main(["silent"]), code)
                    logged = self.last_log()
                    self.assertEqual(logged["result"], result)
                    self.assertEqual(logged["needs_attention"], code != 0)
                    self.assertIn("notification_warning", logged)

    def test_multi_account_daily_run_sends_one_final_summary(self):
        os.environ["WORKBUDDY_FEISHU_WEBHOOK"] = self.WEBHOOK
        contexts = [("a", "a.info", None), ("b", "b.info", None)]
        with patch.object(signin, "credential_plan", return_value=(contexts, [])), \
                patch.object(signin, "_record_account_run"), \
                patch.object(signin, "_run_one_account", side_effect=[
                    (0, {"result": "CLAIMED", "report": "a claimed", "credits_gained": 1}, False, []),
                    (0, {"result": "CLAIMED", "report": "b claimed", "credits_gained": 2}, False, []),
                ]):
            self.assertEqual(signin.main(["silent"]), 0)
        self.assertEqual(self.urlopen.call_count, 1)
        text = json.loads(self.urlopen.call_args.args[0].data)["content"]["text"]
        self.assertIn("a claimed", text)
        self.assertIn("b claimed", text)
        self.assertEqual(self.last_log()["credits_gained"], 3)


if __name__ == "__main__":
    unittest.main()
