import base64
import copy
import io
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import signin


FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "sym-v1.json").read_text(encoding="utf-8"))
NODE = shutil.which("node")


def session(token="synthetic-token"):
    return {"auth": {"accessToken": token, "refreshToken": {"broken": True},
                     "endpoint": "https://copilot.tencent.com", "domain": "www.workbuddy.cn"},
            "account": {"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise"}}


def wrapper(**changes):
    inner = dict(FIXTURE["envelope"], **changes)
    return {"$wbEncrypted": 1, "envelope": base64.b64encode(json.dumps(inner).encode()).decode()}


class AuthTests(unittest.TestCase):
    def setUp(self):
        signin._start_budget()
        signin._sensitive_values.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.auth_file = Path(self.temp.name) / "session.json"
        self.auth_file.write_text(json.dumps(session()), encoding="utf-8")
        self.environment = patch.dict(os.environ, {
            "WORKBUDDY_AUTH_FILE": str(self.auth_file),
            "WORKBUDDY_SIGNIN_LOG": str(Path(self.temp.name) / "signin.log"),
            "WORKBUDDY_SERVERCHAN_SENDKEY": "",
            "WORKBUDDY_FEISHU_WEBHOOK": "",
            "WORKBUDDY_FEISHU_SECRET": "",
            "WORKBUDDY_ENV_FILE": str(Path(self.temp.name) / ".env"),
            # 隔离账号清单：否则本机绑过账号时，_run 会轮转真实账号，测试变成联网跑。
            "WORKBUDDY_ACCOUNTS_DIR": str(Path(self.temp.name) / "accounts"),
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_plaintext_preserves_metadata_without_runtime_or_mutation(self):
        value = session()
        before = copy.deepcopy(value)
        with patch.object(signin, "find_workbuddy_runtime") as runtime:
            resolved = signin.resolve_session(value)
        runtime.assert_not_called()
        self.assertEqual(value, before)
        self.assertIsNot(resolved, value)
        headers = signin.build_headers(resolved)
        self.assertEqual(headers["Authorization"], "Bearer synthetic-token")
        self.assertEqual(headers["X-User-Id"], "synthetic-user")
        self.assertEqual(headers["X-Enterprise-Id"], "synthetic-enterprise")
        self.assertEqual(headers["X-Domain"], "www.workbuddy.cn")

    def test_invalid_tokens_never_reach_network(self):
        values = [[], 42, True, {}, {"$wbEncrypted": 2, "envelope": "AA=="},
                  {"$wbEncrypted": True, "envelope": "AA=="}, "a\nb", " a", "{'token': 1}"]
        for value in values:
            with self.subTest(value=value):
                self.auth_file.write_text(json.dumps(session(value)), encoding="utf-8")
                with patch.object(signin, "post") as post, patch.object(signin, "emit") as emit:
                    self.assertNotEqual(signin._run("status"), 0)
                post.assert_not_called()
                self.assertEqual(emit.call_args.args[0]["result"], "AUTH_ERROR")

    def test_headers_reject_unresolved_envelope(self):
        with self.assertRaises(signin.AuthError):
            signin.build_headers(session(FIXTURE["wrapper"]))

    def test_malformed_sessions_and_header_injection_are_rejected(self):
        values = [[], 1, {"auth": [], "account": {}}, {"auth": {}, "account": []}]
        for field in ("uid", "enterpriseId"):
            value = session()
            value["account"][field] = "x\r\nInjected: yes"
            values.append(value)
        for endpoint in ([], "http://host", "https://user:pass@host", "https://host:bad", "https://host\n"):
            value = session()
            value["auth"]["endpoint"] = endpoint
            values.append(value)
        for value in values:
            with self.subTest(value=value), self.assertRaises(signin.AuthError):
                signin.resolve_session(value)

    def test_optional_empty_headers_remain_compatible(self):
        value = session()
        value["account"]["enterpriseId"] = ""
        value["auth"]["domain"] = ""
        self.assertNotIn("X-Domain", signin.build_headers(signin.resolve_session(value)))

    def test_enterprise_headers_follow_account_type(self):
        cases = (
            ({"uid": "synthetic-user"}, ()),
            ({"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise"},
             ("X-Enterprise-Id", "X-Tenant-Id")),
            ({"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise",
              "type": "personal"}, ("X-Enterprise-Id", "X-Tenant-Id")),
            ({"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise",
              "type": "ultimate"}, ()),
            ({"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise",
              "type": "exclusive"}, ()),
            ({"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise",
              "type": "enterprise"}, ()),
            ({"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise",
              "type": "Ultimate"}, ()),
            ({"uid": "synthetic-user", "enterpriseId": "synthetic-enterprise",
              "type": "EXCLUSIVE"}, ()),
        )
        for account, expected in cases:
            value = session()
            value["account"] = account
            with self.subTest(account=account):
                headers = signin.build_headers(signin.resolve_session(value))
                self.assertEqual(headers["X-User-Id"], "synthetic-user")
                for name in ("X-Enterprise-Id", "X-Tenant-Id"):
                    if name in expected:
                        self.assertEqual(headers[name], "synthetic-enterprise")
                    else:
                        self.assertNotIn(name, headers)

    def test_enterprise_account_headers_flow_to_signin_and_growth(self):
        for account_type in ("ultimate", "exclusive"):
            value = session()
            value["account"]["type"] = account_type
            self.auth_file.write_text(json.dumps(value), encoding="utf-8")
            with patch.object(signin, "run_daily", return_value=(0, {"result": "OK"}, True)) as daily, \
                    patch.object(signin, "run_growth", return_value=(0, {"result": "GROWTH"})) as growth:
                signin._run_one_account("auto", self.auth_file)
                signin._run_one_account("growth", self.auth_file)
            with self.subTest(account_type=account_type):
                for call in (daily.call_args, growth.call_args):
                    headers = call.args[0]
                    self.assertEqual(headers["X-User-Id"], "synthetic-user")
                    self.assertNotIn("X-Enterprise-Id", headers)
                    self.assertNotIn("X-Tenant-Id", headers)

    def test_envelope_validation_before_runtime(self):
        invalid = [wrapper(suite=2), wrapper(suite=True), wrapper(keyId="Z" * 16),
                   wrapper(nonce="AA=="), wrapper(authTag="AA=="), wrapper(ciphertext="???"),
                   {"$wbEncrypted": 1, "envelope": base64.b64encode(b"[]").decode()},
                   {"$wbEncrypted": 1, "envelope": "A" * signin.AUTH_INPUT_LIMIT}]
        for value in invalid:
            with self.subTest(value=value), patch.object(signin, "find_workbuddy_runtime") as runtime:
                with self.assertRaises(signin.AuthError):
                    signin.resolve_session(session(value))
                runtime.assert_not_called()

    def test_encrypted_access_ignores_broken_refresh(self):
        original = session(FIXTURE["wrapper"])
        before = copy.deepcopy(original)
        with patch.object(signin, "find_workbuddy_runtime", return_value="runtime"), \
                patch.object(signin, "_run_auth_helper", return_value={"accessToken": FIXTURE["token"]}) as helper:
            resolved = signin.resolve_session(original)
        self.assertEqual(resolved["auth"]["accessToken"], FIXTURE["token"])
        self.assertEqual(original, before)
        self.assertEqual(set(helper.call_args.args[1]), {"operation", "value"})

    def test_doctor_only_probes_and_does_not_request_network(self):
        with patch.object(signin, "find_workbuddy_runtime", return_value="runtime"), \
                patch.object(signin, "_run_auth_helper", return_value={"electron": "37.10.3"}) as helper, \
                patch.object(signin, "post") as post:
            out = signin.run_doctor(session(FIXTURE["wrapper"]))
        self.assertFalse(out["online_checked"])
        self.assertEqual(helper.call_args.args[1], {"operation": "probe"})
        self.assertNotIn("accessToken", json.dumps(out))
        post.assert_not_called()

    def test_all_silent_modes_log_auth_errors(self):
        self.auth_file.write_text(json.dumps(session(wrapper(suite=99))), encoding="utf-8")
        before = self.auth_file.read_bytes()
        for action in ("silent", "silent-poll", "silent-growth"):
            with patch.object(signin, "post") as post:
                self.assertEqual(signin._run(action), 1)
            post.assert_not_called()
        log = Path(os.environ["WORKBUDDY_SIGNIN_LOG"]).read_text(encoding="utf-8")
        self.assertEqual(log.count('"result": "AUTH_ERROR"'), 3)
        for line in log.splitlines():
            out = json.loads(line.split("] ", 1)[1])
            self.assertEqual(out["reason"], "UNSUPPORTED_ENVELOPE")
            self.assertIn("更新到最新版", out["update_hint"])
            self.assertIn("https://github.com/88lin/workbuddy-auto-signin\n", out["update_hint"])
            self.assertIn("https://github.com/88lin/workbuddy-auto-signin/issues", out["update_hint"])
        self.assertNotIn("envelope", log)
        self.assertEqual(self.auth_file.read_bytes(), before)

    def test_status_output_only_suggests_updating_on_failure(self):
        for reply, code in (((200, {"code": 0, "data": {"active": True}}), 0),
                            ((404, {"msg": "endpoint not found"}), 1)):
            stdout = io.StringIO()
            with self.subTest(reply=reply), patch("sys.stdout", stdout), \
                    patch.object(signin, "post", return_value=reply):
                self.assertEqual(signin.main(["status", "--account", "current"]), code)
                out = json.loads(stdout.getvalue())
                self.assertEqual("update_hint" in out, code != 0)

    def test_output_redacts_token_even_in_nested_errors(self):
        signin.resolve_session(session())
        out = io.StringIO()
        with patch("sys.stdout", out):
            signin.emit({"body": {"error": "echo synthetic-token"}}, "status")
        self.assertNotIn("synthetic-token", out.getvalue())
        self.assertIn("[REDACTED]", out.getvalue())

    def test_auth_rejection_stops_daily_work(self):
        for status, result in ((401, "AUTH_REJECTED"), (403, "FORBIDDEN")):
            with self.subTest(status=status), patch.object(signin, "post", return_value=(status, {})) as post, \
                    patch.object(signin, "run_growth") as growth:
                code, out, quiet = signin.run_daily({}, "https://example.com")
            self.assertEqual((code, out["result"], quiet), (1, result, False))
            self.assertEqual(post.call_count, 1)
            growth.assert_not_called()

    def test_failed_checkin_status_does_not_send_a_claim(self):
        body = {"code": 123, "msg": "not available", "data": {"today_checked_in": False}}
        for action in ("auto", "status", "all"):
            with self.subTest(action=action), patch.object(
                signin, "post", return_value=(200, body)
            ) as post:
                if action == "auto":
                    code, _ = signin.run_auto({}, "https://test.invalid")
                else:
                    code, _, _, _ = signin._dispatch(action, {}, "https://test.invalid")
                self.assertEqual(code, 1)
                self.assertEqual(post.call_count, 1)

    def test_missing_checkin_status_does_not_send_an_automatic_claim(self):
        with patch.object(signin, "post", return_value=(200, {"code": 0, "data": {}})) as post:
            code, out = signin.run_auto({}, "https://test.invalid")
        self.assertEqual((code, out["result"]), (1, "UNKNOWN"))
        self.assertEqual(post.call_count, 1)

    def test_checkin_claim_classifies_business_failure_and_already_signed(self):
        status = 200, {"code": 0, "data": {"active": True, "today_checked_in": False}}
        cases = (
            ((200, {"code": 123, "data": {"credit": 25}}), False),
            ((500, {"code": 0, "data": {"credit": 25}}), False),
            ((500, None), False),
            ((200, None), True),
            ((200, {"code": 10001, "msg": "今日已签到"}), True),
            ((400, {"code": 10001, "msg": "今天已签到，请勿重复签到"}), True),
            ((400, {"code": 10001}), False),
            ((200, {"code": 10001, "msg": "企业账号不支持该操作"}), False),
            ((400, {"code": 10001, "msg": "企业账号不支持该操作"}), False),
            ((200, {"code": 10001, "msg": "今日尚未完成签到"}), False),
            ((200, {"raw": "<html>gateway error</html>"}), False),
        )
        for reply, already in cases:
            def fake_post(url, *args, **kwargs):
                return reply if url.endswith("/daily-checkin") else status

            with self.subTest(reply=reply), patch.object(signin, "post", side_effect=fake_post):
                auto_code, out = signin.run_auto({}, "https://test.invalid")
                claim_code, _, _, _ = signin._dispatch("claim", {}, "https://test.invalid")
                self.assertEqual((auto_code, claim_code), (0, 0) if already else (1, 1))
                if already:
                    self.assertEqual(out["result"], "ALREADY")
                else:
                    self.assertNotIn("credit", out)

    def test_enterprise_rejection_is_logged_by_the_polling_command(self):
        status = 200, {"code": 0, "data": {"active": True, "today_checked_in": False}}
        refused = 200, {"code": 10001, "msg": "企业账号不支持该操作"}
        idle_growth = 0, {"result": "GROWTH", "report": "空跑", "idle": True}
        with (
            patch.object(signin, "post", side_effect=[status, refused]),
            patch.object(signin, "run_growth", return_value=idle_growth),
        ):
            self.assertEqual(signin._run("silent-poll"), 1)

        log = Path(os.environ["WORKBUDDY_SIGNIN_LOG"]).read_text(encoding="utf-8")
        _, _, payload = log.partition("] ")
        out = json.loads(payload)
        self.assertEqual(out["result"], "ERROR")
        self.assertTrue(out["needs_attention"])
        self.assertIn("企业账号不支持该操作", out["report"])

    def test_successful_signin_is_preserved_if_growth_auth_fails(self):
        with patch.object(signin, "run_auto", return_value=(0, {"result": "CLAIMED", "report": "claimed"})), \
                patch.object(signin, "run_growth", return_value=(1, signin._auth_failure(401))):
            code, out, quiet = signin.run_daily({}, "https://example.com")
        self.assertEqual(code, 1)
        self.assertEqual(out["result"], "CLAIMED")
        self.assertEqual(out["growth_result"], "AUTH_REJECTED")
        self.assertTrue(out["needs_attention"])
        self.assertFalse(quiet)

    @unittest.skipUnless(os.name == "nt", "Windows pythonw integration")
    def test_pythonw_silent_poll_logs_without_console(self):
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        if not pythonw.is_file():
            self.skipTest("pythonw is not installed")
        self.auth_file.write_text(json.dumps(session(wrapper(suite=99))), encoding="utf-8")
        result = subprocess.run([str(pythonw), str(Path(signin.__file__).resolve()), "silent-poll"],
                                timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
        self.assertEqual(result.returncode, 1)
        log = Path(os.environ["WORKBUDDY_SIGNIN_LOG"]).read_text(encoding="utf-8")
        self.assertIn('"reason": "UNSUPPORTED_ENVELOPE"', log)
        self.assertNotIn(FIXTURE["token"], log)

    def test_growth_classifies_auth_and_permission_failures(self):
        for status, result in ((401, "AUTH_REJECTED"), (403, "FORBIDDEN")):
            with self.subTest(status=status), patch.object(signin, "get", return_value=(status, {})) as get, \
                    patch.object(signin, "post") as post:
                code, out = signin.run_growth({}, "https://example.com")
            self.assertEqual((code, out["result"]), (1, result))
            self.assertEqual(get.call_count, 1)
            post.assert_not_called()

    def test_business_forbidden_stays_locked(self):
        self.assertTrue(signin._is_tier_locked(403, {"msg": "连续登录天数不足"}))
        self.assertFalse(signin._is_tier_locked(403, {"msg": "permission denied"}))

    def test_debug_failures_are_nonzero_and_all_does_not_claim(self):
        for status in (401, 403, 500, signin.CODE_NO_NETWORK):
            with self.subTest(status=status), patch.object(signin, "post", return_value=(status, {})) as post, \
                    patch.object(signin, "emit"):
                self.assertEqual(signin._run("all"), 1)
                self.assertEqual(post.call_count, 1)

    def test_non_idempotent_post_is_not_retried(self):
        with patch.object(signin, "_request", return_value=(signin.CODE_NO_NETWORK, {})) as request:
            signin.post("https://example.com/claim", {}, {"id": 1})
        self.assertEqual(request.call_count, 1)

    def test_override_never_silently_falls_back(self):
        with patch.dict(os.environ, {"WORKBUDDY_EXE": str(Path(self.temp.name) / "missing")}):
            with self.assertRaises(signin.AuthError) as caught:
                signin.find_workbuddy_runtime()
        self.assertEqual(caught.exception.reason, "INVALID_RUNTIME_PATH")

    def test_macos_uses_bundle_executable(self):
        bundle = Path(self.temp.name) / "WorkBuddy.app"
        (bundle / "Contents").mkdir(parents=True)
        with (bundle / "Contents" / "Info.plist").open("wb") as f:
            plistlib.dump({"CFBundleExecutable": "WorkBuddy Custom"}, f)
        self.assertEqual(signin._mac_runtime(str(bundle)), str(bundle / "Contents" / "MacOS" / "WorkBuddy Custom"))

    def test_platform_runtime_discovery(self):
        for platform in ("win32", "darwin"):
            with self.subTest(platform=platform), patch.dict(os.environ, {"WORKBUDDY_EXE": ""}), \
                    patch.object(sys, "platform", platform), patch("os.path.isfile", return_value=True), \
                    patch("os.access", return_value=True), patch.object(signin, "_mac_runtime", return_value="/Applications/WorkBuddy.app/Contents/MacOS/WorkBuddy"):
                self.assertIn("WorkBuddy", signin.find_workbuddy_runtime())

    def test_linux_deb_runtime_discovery(self):
        runtime = "/opt/WorkBuddy/workbuddy"
        with patch.dict(os.environ, {"WORKBUDDY_EXE": ""}), patch.object(sys, "platform", "linux"), \
                patch.object(os, "name", "posix"), patch("os.path.isfile", side_effect=lambda path: path == runtime), \
                patch("os.access", return_value=True) as access:
            self.assertEqual(signin.find_workbuddy_runtime(), os.path.abspath(runtime))
            access.assert_called_once_with(runtime, os.X_OK)
            with self.assertRaises(signin.AuthError) as caught:
                signin.find_workbuddy_runtime(signin.EDITION_AI)
            self.assertEqual(caught.exception.reason, "RUNTIME_NOT_FOUND")
            access.return_value = False
            with self.assertRaises(signin.AuthError) as caught:
                signin.find_workbuddy_runtime()
            self.assertEqual(caught.exception.reason, "RUNTIME_NOT_FOUND")

    def test_linux_cli_auth_path(self):
        with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": "", "XDG_DATA_HOME": self.temp.name}):
            expected = os.path.join(self.temp.name, signin.CLI_AUTH_BASENAME)
            with patch("os.path.exists", side_effect=lambda path: path == expected):
                self.assertEqual(signin.find_auth_file()[0], expected)

    def test_linux_desktop_auth_path(self):
        home = Path(self.temp.name)
        for xdg_data_home, data_dir in (("", home / ".local" / "share"),
                                        (str(home / "xdg-data"), home / "xdg-data")):
            desktop = data_dir / signin.AUTH_BASENAME
            cli = data_dir / signin.CLI_AUTH_BASENAME
            desktop.parent.mkdir(parents=True)
            desktop.touch()
            with self.subTest(xdg_data_home=xdg_data_home), patch.object(sys, "platform", "linux"), \
                    patch.dict(os.environ, {"XDG_DATA_HOME": xdg_data_home}, clear=True), \
                    patch("os.path.expanduser", return_value=str(home)):
                self.assertEqual(signin.find_auth_file()[0], str(desktop))
                cli.touch()
                self.assertEqual(signin.find_auth_file()[0], str(cli))

    def test_windows_cli_auth_path(self):
        with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": "", "LOCALAPPDATA": self.temp.name}):
            expected = os.path.join(self.temp.name, signin.CLI_AUTH_BASENAME)
            with patch("os.path.exists", side_effect=lambda path: path == expected):
                self.assertEqual(signin.find_auth_file()[0], expected)

    def test_windows_vscode_extension_auth_path(self):
        # issue #69：只有 VSCode CodeBuddy 扩展登录态时，凭据文件名带 @vscode 后缀。
        home = Path(self.temp.name)
        local = home / "AppData" / "Local"
        expected = str(local / signin.VSCODE_AUTH_BASENAME)
        with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": "", "LOCALAPPDATA": str(local)}, clear=False), \
                patch("os.path.expanduser", return_value=str(home)), \
                patch("os.path.exists", side_effect=lambda path: path == expected):
            found, looked_in = signin.find_auth_file()
        self.assertEqual(found, expected)
        self.assertIn(expected, looked_in)

    def test_vscode_auth_ranks_after_desktop_and_cli(self):
        home = Path(self.temp.name)
        local = home / "AppData" / "Local"
        desktop = local / signin.AUTH_BASENAME
        ai_desktop = local / signin.AI_AUTH_BASENAME
        cli = local / signin.CLI_AUTH_BASENAME
        vscode = local / signin.VSCODE_AUTH_BASENAME
        for p in (desktop, ai_desktop, cli, vscode):
            p.parent.mkdir(parents=True, exist_ok=True)

        def found():
            with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": "", "LOCALAPPDATA": str(local)}, clear=False), \
                    patch("os.path.expanduser", return_value=str(home)):
                return signin.find_auth_file()[0]

        vscode.touch()
        self.assertEqual(found(), str(vscode))
        cli.touch()
        self.assertEqual(found(), str(cli))
        ai_desktop.touch()
        self.assertEqual(found(), str(ai_desktop))
        desktop.touch()
        self.assertEqual(found(), str(desktop))

    def test_vscode_auth_plaintext_needs_no_desktop_runtime(self):
        # 扩展凭据是明文 JSON（domain=www.codebuddy.cn）：没有桌面端可执行程序也能直接用。
        home = Path(self.temp.name)
        local = home / "AppData" / "Local"
        vscode = local / signin.VSCODE_AUTH_BASENAME
        vscode.parent.mkdir(parents=True, exist_ok=True)
        value = session("synthetic-vscode-token")
        value["auth"].pop("endpoint", None)
        value["auth"]["domain"] = "www.codebuddy.cn"
        vscode.write_text(json.dumps(value), encoding="utf-8")
        with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": "", "LOCALAPPDATA": str(local)}, clear=False), \
                patch("os.path.expanduser", return_value=str(home)), \
                patch.object(signin, "find_workbuddy_runtime",
                             side_effect=AssertionError("明文凭据不应查找桌面端运行时")):
            path = signin.find_auth_file()[0]
            self.assertEqual(path, str(vscode))
            resolved = signin.resolve_session(signin.load_session(path))
            headers = signin.build_headers(resolved)
        self.assertEqual(headers["Authorization"], "Bearer synthetic-vscode-token")
        self.assertEqual(headers["X-User-Id"], "synthetic-user")
        self.assertEqual(signin.session_endpoint(resolved), signin.DEFAULT_ENDPOINT)

    def test_migrated_workbuddy_auth_path_takes_priority_over_legacy(self):
        home = Path(self.temp.name)
        local = home / "AppData" / "Local"
        migrated = home / ".workbuddy" / "auth" / "workbuddy-desktop.info"
        legacy = local / signin.AUTH_BASENAME
        migrated_ai = home / ".workbuddy" / "auth" / "workbuddy-desktop-ai.info"
        legacy_ai = local / signin.AI_AUTH_BASENAME
        env = {"WORKBUDDY_AUTH_FILE": "", "LOCALAPPDATA": str(local)}
        with patch.dict(os.environ, env), patch("os.path.expanduser", return_value=str(home)):
            both = {str(migrated), str(legacy)}
            with patch("os.path.exists", side_effect=lambda path: path in both):
                self.assertEqual(signin.find_auth_file()[0], str(migrated))
            with patch("os.path.exists", side_effect=lambda path: path == str(legacy)):
                self.assertEqual(signin.find_auth_file()[0], str(legacy))
            both_ai = {str(migrated_ai), str(legacy_ai)}
            with patch("os.path.exists", side_effect=lambda path: path in both_ai):
                self.assertEqual(signin.find_auth_file()[0], str(migrated_ai))


class CredentialRewriteRetryTests(unittest.TestCase):
    """客户端重写凭据文件瞬间读到空/半截 JSON 时按短暂窗口延迟重读（issue #59）。"""

    def setUp(self):
        signin._start_budget()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.auth_file = Path(self.temp.name) / "workbuddy-desktop.info"

    def test_retry_recovers_when_credential_is_rewritten_mid_read(self):
        cases = (
            ("empty", b""),
            ("truncated", b'{"auth": {"accessToken": "synthetic-token"'),
            ("partial-utf8", b'{"auth": {"accessToken": "\xe4\xb8'),
        )
        for name, partial in cases:
            with self.subTest(kind=name):
                self.auth_file.write_bytes(partial)
                original = signin.load_session
                calls = []

                def flaky_load(path):
                    calls.append(path)
                    try:
                        return original(path)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        if len(calls) == 1:
                            # 客户端在两次读取之间写完凭据文件
                            self.auth_file.write_text(json.dumps(session()), encoding="utf-8")
                        raise

                with patch.object(signin, "load_session", side_effect=flaky_load), \
                        patch.object(signin.time, "sleep") as sleep:
                    loaded = signin.load_session_retry(self.auth_file)
                self.assertEqual(loaded["account"]["uid"], "synthetic-user")
                self.assertEqual(len(calls), 2)
                sleep.assert_called_once_with(2.0)

    def test_persistent_recent_corruption_uses_bounded_attempts(self):
        self.auth_file.write_bytes(b"{")
        with patch.object(signin.time, "sleep") as sleep, \
                self.assertRaises(json.JSONDecodeError):
            signin.load_session_retry(self.auth_file, attempts=3, delay=2.0)
        self.assertEqual([call.args for call in sleep.call_args_list], [(2.0,), (2.0,)])

    def test_retry_recovers_from_intermediate_sessionless_json(self):
        cases = (
            ("empty-object", {}),
            ("null-fields", {"auth": None, "account": None}),
            ("account-only", {"account": {"uid": "synthetic-user"}}),
        )
        for name, intermediate in cases:
            with self.subTest(kind=name):
                self.auth_file.write_text(json.dumps(intermediate), encoding="utf-8")
                original = signin.load_session
                calls = []

                def flaky_load(path):
                    calls.append(path)
                    return original(path)

                def complete_rewrite(seconds):
                    if len(calls) == 1:
                        self.auth_file.write_text(json.dumps(session()), encoding="utf-8")

                with patch.object(signin, "load_session", side_effect=flaky_load), \
                        patch.object(signin.time, "sleep", side_effect=complete_rewrite) as sleep:
                    loaded = signin.load_session_retry(self.auth_file)
                self.assertEqual(loaded["account"]["uid"], "synthetic-user")
                self.assertEqual(len(calls), 2)
                sleep.assert_called_once_with(2.0)

    def test_recent_invalid_format_fails_without_waiting(self):
        bad = session()
        bad["account"]["uid"] = 12345
        self.auth_file.write_text(json.dumps(bad), encoding="utf-8")
        calls = []
        original = signin.load_session

        def counting_load(path):
            calls.append(path)
            return original(path)

        with patch.object(signin, "load_session", side_effect=counting_load), \
                patch.object(signin.time, "sleep") as sleep, \
                self.assertRaises(signin.AuthError) as caught:
            signin.load_session_retry(self.auth_file)
        self.assertEqual(caught.exception.reason, "INVALID_FORMAT")
        self.assertEqual(len(calls), 1)
        sleep.assert_not_called()

    def test_rewrite_window_includes_both_endpoints_to_the_nanosecond(self):
        self.auth_file.write_bytes(b"{")
        mtime_ns = self.auth_file.stat().st_mtime_ns
        window_ns = int(signin.CREDENTIAL_REWRITE_WINDOW_SECONDS * 1_000_000_000)
        for age_ns, retries in ((-1, 0), (0, 1), (window_ns, 1), (window_ns + 1, 0)):
            with self.subTest(age_ns=age_ns):
                with patch.object(signin.time, "time_ns", return_value=mtime_ns + age_ns), \
                        patch.object(signin.time, "sleep") as sleep, \
                        self.assertRaises(json.JSONDecodeError):
                    signin.load_session_retry(self.auth_file, attempts=2)
                self.assertEqual(sleep.call_count, retries)

    def test_future_timestamp_fails_without_waiting(self):
        self.auth_file.write_text("{}", encoding="utf-8")
        future = time.time() + signin.CREDENTIAL_REWRITE_WINDOW_SECONDS + 3600
        os.utime(self.auth_file, (future, future))
        with patch.object(signin.time, "sleep") as sleep, \
                self.assertRaises(signin.AuthError) as caught:
            signin.load_session_retry(self.auth_file)
        self.assertEqual(caught.exception.reason, "MISSING_SESSION")
        sleep.assert_not_called()

    def test_stale_corrupt_credential_fails_without_waiting(self):
        cases = (
            ("truncated-json", b"{", json.JSONDecodeError),
            ("partial-utf8", b'{"auth": "\xe4\xb8', UnicodeDecodeError),
        )
        for name, content, error in cases:
            with self.subTest(kind=name):
                self.auth_file.write_bytes(content)
                old = time.time() - signin.CREDENTIAL_REWRITE_WINDOW_SECONDS - 60
                os.utime(self.auth_file, (old, old))
                calls = []
                original = signin.load_session

                def counting_load(path):
                    calls.append(path)
                    return original(path)

                with patch.object(signin, "load_session", side_effect=counting_load), \
                        patch.object(signin.time, "sleep") as sleep, \
                        self.assertRaises(error):
                    signin.load_session_retry(self.auth_file)
                self.assertEqual(len(calls), 1)
                sleep.assert_not_called()

    def test_stale_sessionless_credential_fails_without_waiting(self):
        self.auth_file.write_text("{}", encoding="utf-8")
        old = time.time() - signin.CREDENTIAL_REWRITE_WINDOW_SECONDS - 60
        os.utime(self.auth_file, (old, old))
        with patch.object(signin.time, "sleep") as sleep, \
                self.assertRaises(signin.AuthError) as caught:
            signin.load_session_retry(self.auth_file)
        self.assertEqual(caught.exception.reason, "MISSING_SESSION")
        sleep.assert_not_called()

    def test_status_reports_auth_error_for_stale_sessionless_credential(self):
        self.auth_file.write_text("{}", encoding="utf-8")
        old = time.time() - signin.CREDENTIAL_REWRITE_WINDOW_SECONDS - 60
        os.utime(self.auth_file, (old, old))
        with patch.object(signin.time, "sleep") as sleep, patch.object(signin, "post") as post:
            code, out, quiet, steps = signin._run_one_account("status", self.auth_file)
        self.assertEqual(code, 1)
        self.assertEqual(out["result"], "NO_SESSION")
        self.assertEqual(out["reason"], "MISSING_SESSION")
        sleep.assert_not_called()
        post.assert_not_called()

    def test_permission_error_retry_budget_is_unchanged(self):
        with patch.object(signin, "load_session",
                          side_effect=PermissionError(13, "locked")) as loader, \
                patch.object(signin.time, "sleep") as sleep:
            with self.assertRaises(PermissionError):
                signin.load_session_retry(self.auth_file, attempts=3, delay=2.0)
        self.assertEqual(loader.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_status_recovers_from_rewrite_window(self):
        self.auth_file.write_bytes(b"")
        original = signin.load_session
        first = [True]

        def flaky_load(path):
            if first[0]:
                first[0] = False
                self.auth_file.write_text(json.dumps(session()), encoding="utf-8")
                raise json.JSONDecodeError("Expecting value", "", 0)
            return original(path)

        with patch.object(signin, "load_session", side_effect=flaky_load), \
                patch.object(signin.time, "sleep") as sleep, \
                patch.object(signin, "post",
                             return_value=(200, {"code": 0, "data": {"active": True}})) as post:
            code, out, quiet, steps = signin._run_one_account("status", self.auth_file)
        self.assertEqual(code, 0)
        self.assertEqual(out["result"], "OK")
        self.assertTrue(steps and steps[0]["step"] == "status" and steps[0]["http"] == 200)
        self.assertEqual(post.call_count, 1)
        self.assertEqual(post.call_args.args[1]["Authorization"], "Bearer synthetic-token")
        sleep.assert_called_once_with(2.0)

    def test_status_reports_existing_error_for_persistent_corruption(self):
        self.auth_file.write_bytes(b"{")
        with patch.object(signin.time, "sleep"), patch.object(signin, "post") as post:
            code, out, quiet, steps = signin._run_one_account("status", self.auth_file)
        self.assertEqual(code, 2)
        self.assertEqual(out["result"], "ERROR")
        self.assertTrue(out["needs_attention"])
        self.assertIn("不是合法 JSON", out["report"])
        post.assert_not_called()


@unittest.skipUnless(NODE, "Node is needed only to test the embedded helper")
class HelperTests(unittest.TestCase):
    def setUp(self):
        signin._start_budget()
        self.stub = "process._linkedBinding = () => ({loggerGet: () => " + json.dumps(json.dumps(FIXTURE["build_payload"])) + "});\n"

    def run_helper(self, value=None, code=None, operation="decrypt"):
        code = self.stub + signin.AUTH_HELPER_JS if code is None else code
        request = {"operation": operation}
        if operation == "decrypt":
            request["value"] = value or FIXTURE["wrapper"]
        with patch.object(signin, "AUTH_HELPER_JS", code):
            return signin._run_auth_helper(NODE, request)

    def assert_failure(self, reason, **kwargs):
        with self.assertRaises(signin.AuthError) as caught:
            self.run_helper(**kwargs)
        self.assertEqual(caught.exception.reason, reason)
        self.assertNotIn(FIXTURE["token"], str(caught.exception))
        self.assertNotIn(FIXTURE["build_payload"]["atRestSecretKey"], str(caught.exception))

    def test_independent_aesgcm_fixture(self):
        self.assertEqual(self.run_helper()["accessToken"], FIXTURE["token"])

    def test_ciphertext_tampering_fails_authentication(self):
        ciphertext = bytearray(base64.b64decode(FIXTURE["envelope"]["ciphertext"]))
        ciphertext[0] ^= 1
        self.assert_failure("DECRYPT_FAILED", value=wrapper(ciphertext=base64.b64encode(ciphertext).decode()))

    def test_key_mismatch_and_unsupported_suite(self):
        self.assert_failure("KEY_MISMATCH", value=wrapper(keyId="0" * 16))
        self.assert_failure("UNSUPPORTED_ENVELOPE", value=wrapper(suite=2))

    def test_invalid_envelopes_are_rejected_in_child(self):
        for value in (wrapper(nonce="AA=="), wrapper(authTag="AA=="), wrapper(ciphertext="?"),
                      {"$wbEncrypted": 1, "envelope": "W10="}):
            with self.subTest(value=value):
                self.assert_failure("INVALID_FORMAT", value=value)

    def test_missing_native_binding_has_fixed_error(self):
        self.assert_failure("RUNTIME_UNAVAILABLE", code=signin.AUTH_HELPER_JS)

    def test_probe_never_reads_key_material(self):
        code = "process._linkedBinding=()=>({loggerGet:()=>{throw Error('must not run')}});\n" + signin.AUTH_HELPER_JS
        self.assertTrue(self.run_helper(code=code, operation="probe")["ok"])

    def test_protocol_failures_do_not_expose_captured_output(self):
        cases = ["process.stdout.write('sensitive-noise');", "process.exit(0);",
                 "process.stdout.write(JSON.stringify({version:2,ok:true,accessToken:'synthetic-token'}));",
                 "process.stdout.write(JSON.stringify({version:1,ok:true,accessToken:{bad:1}}));",
                 "process.stdout.write(JSON.stringify({version:1,ok:false,reason:'sensitive-noise'}));process.exitCode=1;"]
        for code in cases:
            with self.subTest(code=code):
                self.assert_failure("HELPER_PROTOCOL", code=code)

    def test_output_limits(self):
        for stream, limit in (("stdout", signin.AUTH_OUTPUT_LIMIT), ("stderr", 8192)):
            with self.subTest(stream=stream):
                self.assert_failure("HELPER_PROTOCOL", code="process.%s.write('x'.repeat(%d));setInterval(()=>{},1000);" % (stream, limit + 1))

    def test_timeout_kills_and_reaps_process(self):
        processes = []
        original = subprocess.Popen
        def spawn(*args, **kwargs):
            process = original(*args, **kwargs)
            processes.append(process)
            return process
        before = time.monotonic()
        with patch.object(signin, "AUTH_HELPER_TIMEOUT", 0.2), patch.object(signin.subprocess, "Popen", side_effect=spawn):
            self.assert_failure("HELPER_TIMEOUT", code="setInterval(()=>{},1000);")
        self.assertLess(time.monotonic() - before, 3)
        self.assertIsNotNone(processes[0].poll())

    def test_total_budget_prevents_start(self):
        with patch.object(signin, "_budget_left", return_value=0), patch.object(signin.subprocess, "Popen") as popen:
            self.assert_failure("HELPER_TIMEOUT")
        popen.assert_not_called()

    def test_runtime_environment_and_argv_contain_no_credentials(self):
        calls = []
        original = subprocess.Popen
        def spawn(*args, **kwargs):
            calls.append((args, kwargs))
            return original(*args, **kwargs)
        with patch.dict(os.environ, {"NODE_OPTIONS": "--invalid", "WORKBUDDY_SECRET": "sensitive-env"}), \
                patch.object(signin.subprocess, "Popen", side_effect=spawn):
            self.run_helper()
        args, kwargs = calls[0]
        self.assertNotIn("NODE_OPTIONS", kwargs["env"])
        self.assertNotIn("WORKBUDDY_SECRET", kwargs["env"])
        self.assertNotIn(FIXTURE["wrapper"]["envelope"], str(args))
        self.assertFalse(kwargs["shell"])
        if os.name == "nt":
            self.assertEqual(kwargs["creationflags"], subprocess.CREATE_NO_WINDOW)


if __name__ == "__main__":
    unittest.main()
