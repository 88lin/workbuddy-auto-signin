"""Tests for WorkBuddy 5.12.1 launcher resolution and helper line parsing."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import signin
try:
    from test_auth import NODE, wrapper
except ImportError:
    from tests.test_auth import NODE, wrapper


class VersionedRuntimeDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "WorkBuddy"
        self.root.mkdir()
        self.launcher = self.root / "WorkBuddy.exe"
        self.launcher.write_bytes(b"launcher")
        os.chmod(self.launcher, 0o755)

    def _make_version(self, ver, exe_name="WorkBuddy-app.exe", manifest=True):
        vdir = self.root / "versions" / ver
        vdir.mkdir(parents=True, exist_ok=True)
        exe = vdir / exe_name
        exe.write_bytes(b"app")
        os.chmod(exe, 0o755)
        if manifest:
            (vdir / ".versioned-layout-complete.json").write_text(
                json.dumps({"version": ver, "executable": exe_name}),
                encoding="utf-8",
            )
        return exe

    def test_resolves_active_version_from_activation_record(self):
        self._make_version("5.11.0")
        target = self._make_version("5.12.1")
        (self.root / "activation.record").write_text(
            "WB-ACTIVATION-1\n1\nhealthy\n5.12.1\n-\n0\n",
            encoding="utf-8",
        )
        resolved = signin._resolve_versioned_runtime(str(self.launcher))
        self.assertEqual(resolved, os.path.abspath(str(target)))

    def test_rejects_traversal_in_activation_record_and_falls_back_to_highest_semver(self):
        self._make_version("5.9.9")
        newest = self._make_version("5.12.1")
        (self.root / "activation.record").write_text(
            "WB-ACTIVATION-1\n1\nhealthy\n../../evil\n-\n0\n",
            encoding="utf-8",
        )
        resolved = signin._resolve_versioned_runtime(str(self.launcher))
        self.assertEqual(resolved, os.path.abspath(str(newest)))

    def test_fixed_executable_is_discovered_without_manifest(self):
        target = self._make_version("5.12.2", manifest=False)
        self.assertEqual(signin._resolve_versioned_runtime(str(self.launcher)), str(target))

    def test_manifest_cannot_select_an_unrelated_executable(self):
        target = self._make_version("5.12.1", manifest=False)
        self._make_version("5.12.1", exe_name="OtherRuntime.exe")
        self.assertEqual(signin._resolve_versioned_runtime(str(self.launcher)), str(target))

    def test_explicit_override_resolves_launcher_but_preserves_pinned_version(self):
        old = self._make_version("5.11.0")
        target = self._make_version("5.12.1")
        (self.root / "activation.record").write_text(
            "WB-ACTIVATION-1\n1\nhealthy\n5.12.1\n-\n0\n",
            encoding="utf-8",
        )
        with patch.object(signin.sys, "platform", "win32"):
            with patch.dict(os.environ, {"WORKBUDDY_EXE": str(self.launcher)}):
                self.assertEqual(signin.find_workbuddy_runtime(), os.path.abspath(str(target)))
            with patch.dict(os.environ, {"WORKBUDDY_EXE": str(old)}):
                self.assertEqual(signin.find_workbuddy_runtime(), os.path.abspath(str(old)))

    def test_bound_account_auth_rejected_includes_rebind_hint(self):
        auth_file = self.root / "workbuddy-desktop.info"
        auth_file.write_text(
            json.dumps({
                "auth": {"accessToken": "synthetic-token", "endpoint": "https://copilot.tencent.com"},
                "account": {"uid": "uid-1"},
            }),
            encoding="utf-8",
        )
        entry = {"name": "work", "uid": "uid-1"}
        with patch.object(signin, "post", return_value=(401, {})):
            code, bound_out, _, _ = signin._run_one_account("status", str(auth_file), label="work", entry=entry)
            _, current_out, _, _ = signin._run_one_account("status", str(auth_file), label=None, entry=None)
        self.assertEqual((code, bound_out["result"]), (1, "AUTH_REJECTED"))
        self.assertIn("退出登录", bound_out["report"])
        self.assertIn("signin.py bind work --force", bound_out["report"])
        self.assertNotIn("bind", current_out["report"])

    def test_doctor_reports_versioned_runtime_metadata(self):
        target = self._make_version("5.12.1")
        sess = {"auth": {"accessToken": wrapper(), "endpoint": "https://copilot.tencent.com"},
                "account": {"uid": "synthetic-user"}}
        with patch.object(signin, "find_workbuddy_runtime", return_value=str(target)), \
                patch.object(signin, "_run_auth_helper", return_value={"electron": "37.10.3"}):
            out = signin.run_doctor(sess)
        self.assertTrue(out["versioned_runtime"])
        self.assertEqual(out["client_version"], "5.12.1")
        self.assertEqual(out["electron_version"], "37.10.3")


@unittest.skipUnless(NODE, "Node is needed to test helper output parsing")
class HardenedHelperTests(unittest.TestCase):
    def setUp(self):
        signin._start_budget()

    def test_helper_tolerates_launcher_prefix_log_lines(self):
        code = (
            "process._linkedBinding = () => ({loggerGet: () => ''});\n"
            "process.stdout.write('activation-log launch version=5.12.1 pendingRevision=0\\n');\n"
            "process.stdout.write('activation-log launch child-started pid=999\\n');\n"
            + signin.AUTH_HELPER_JS
        )
        with patch.object(signin, "AUTH_HELPER_JS", code):
            out = signin._run_auth_helper(NODE, {"operation": "probe"})
        self.assertTrue(out["ok"])
        self.assertIn("electron", out)

    def test_helper_still_rejects_prefix_only_without_valid_json(self):
        code = "process.stdout.write('activation-log launch version=5.12.1\\n');\n"
        with patch.object(signin, "AUTH_HELPER_JS", code):
            with self.assertRaises(signin.AuthError) as caught:
                signin._run_auth_helper(NODE, {"operation": "probe"})
        self.assertEqual(caught.exception.reason, "HELPER_PROTOCOL")


class NewCreditActivitiesTests(unittest.TestCase):
    def setUp(self):
        signin._start_budget()

    def test_progress_done_and_extra_activities_claim_safely(self):
        posts = []

        def fake_get(url, headers):
            if url.endswith("/buddy/travel/status"):
                return 200, {"code": 0, "data": {"state": "idle", "daily_limit_reached": True}}
            if url.endswith("/v2/activity/growth/tasks"):
                if headers.get("X-Client-Platform") == "miniprogram":
                    return 200, {"code": 0, "data": {"tasks": [
                        {"task_code": "desktop_done", "title": "桌面完成任务", "accept_status": "in_progress",
                         "progress": {"current": 1, "target": 1}, "reward_credit": 20},
                        {"task_code": "mp_seq_1", "title": "小程序任务1", "accept_status": "completed",
                         "reward_credit": 100, "reward_energy": 5},
                    ]}}
                return 200, {"code": 0, "data": {"tasks": [
                    {"task_code": "desktop_done", "title": "桌面完成任务", "accept_status": "in_progress",
                     "progress": {"current": 1, "target": 1}, "reward_credit": 20, "reward_energy": 2},
                    {"task_code": "mp_seq_1", "accept_status": "in_progress",
                     "progress": {"current": 0, "target": 1}, "valid_end": "2026-12-01"},
                ]}}
            if url.endswith("/activity/growth/tasks"):
                return 200, {"code": 0, "data": {"tasks": [
                    {"code": "first_chat", "title": "完成一次对话", "status": "completed", "reward_credit": 50},
                    {"code": "skill_installed", "title": "完成技能安装", "status": "available"},
                ]}}
            if url.endswith("/v2/activity/workbuddy/banner"):
                return 200, {"code": 0, "data": {"activity_id": "campaign_dec_2026"}}
            if "/portal/activity/tasks?activity_code=campaign_dec_2026" in url:
                return 200, {"code": 0, "data": {
                    "tasks": [
                        {"task_code": "t1", "title": "冬日活动", "target_count": 1, "reward_credit": 80, "enabled": 1},
                        {"task_code": "t2", "title": "未完成任务", "target_count": 3, "reward_credit": 50, "enabled": 1},
                    ],
                    "progress": [
                        {"task_code": "t1", "progress": 1, "completed_at": "2026-11-30 08:00:00", "claimed_at": None},
                    ],
                }}
            if "/portal/activity/tasks?activity_code=" in url:
                return 200, {"code": 0, "data": {"tasks": [], "progress": []}}
            if url.endswith("/streak"):
                return 200, {"code": 0, "data": {"streak": {"days": 5}, "makeup_cards": 0}}
            if url.endswith("/redeem/summary"):
                return 200, {"code": 0, "data": {"starter_status": "locked", "advanced_status": "locked", "legendary_status": "locked"}}
            if url.endswith("/lottery/chances"):
                return 200, {"code": 0, "data": {"balance": 0}}
            if url.endswith("/buddy/quota"):
                return 200, {"code": 0, "data": {"affordable": 0}}
            if url.endswith("/energy"):
                return 200, {"code": 0, "data": {"balance": 15}}
            return 404, {}

        def fake_post(url, headers, payload=None, retry=False):
            posts.append((url, payload))
            if url.endswith("/v2/activity/growth/tasks/desktop_done/claim"):
                return 200, {"code": 0, "data": {"credit": 20, "energy": 2}}
            if url.endswith("/v2/activity/growth/tasks/mp_seq_1/claim"):
                return 200, {"code": 0, "data": {"credit": 100, "energy": 5}}
            if url.endswith("/activity/growth/tasks/first_chat/claim"):
                return 200, {"code": 0, "data": {"credit": 50}}
            if url.endswith("/billing/meter/check-gift-claimed"):
                return 200, {"code": 0, "data": {"active": True, "claimed": True, "credit_num": 1500}}
            if url.endswith("/billing/meter/compensation-status"):
                return 200, {"code": 0, "data": {"active": True, "claimed": False, "credit_num": 300}}
            if url.endswith("/billing/meter/claim-compensation"):
                return 200, {"code": 0, "data": {"credit": 300}}
            if "/portal/activity/tasks/t1/claim?activity_code=campaign_dec_2026" in url:
                return 200, {"code": 0, "data": {"credit": 80}}
            if url.endswith("/billing/meter/get-user-resource-summary"):
                return 200, {"code": 0, "data": {"TotalCredits": "1080.50000000"}}
            return 404, {}

        with patch.object(signin, "get", side_effect=fake_get), \
                patch.object(signin, "post", side_effect=fake_post):
            code, out = signin.run_growth({}, "https://copilot.tencent.com")

        self.assertEqual(code, 0)
        self.assertEqual(out["credits_gained"], 550)
        self.assertEqual(out["remaining_credits"], 1080.5)
        self.assertFalse(out["idle"])
        self.assertEqual(len(out["pending_activities"]), 1)
        self.assertEqual(out["pending_activities"][0]["task_code"], "t2")
        # desktop_done must only be claimed once despite appearing in both desktop and mp task lists
        claim_urls = [u for u, _ in posts if "desktop_done" in u]
        self.assertEqual(len(claim_urls), 1)
        # never spoof /viewed
        self.assertFalse(any("/viewed" in u for u, _ in posts))

    def test_task_business_errors_do_not_count_as_success(self):
        def fake_get(url, headers):
            if url.endswith("/buddy/travel/status"):
                return 200, {"code": 0, "data": {"state": "traveling"}}
            if url.endswith("/v2/activity/growth/tasks"):
                return 200, {"code": 0, "data": {"tasks": [
                    {"task_code": "accept_me", "accept_status": "not_accepted"},
                    {"task_code": "claim_me", "accept_status": "completed", "reward_credit": 25},
                ]}}
            if url.endswith("/streak"):
                return 200, {"code": 0, "data": {"streak": {"days": 2}, "makeup_cards": 0}}
            return 404, {}

        def fake_post(url, headers, payload=None, **kwargs):
            if url.endswith("/tasks/accept") or url.endswith("/tasks/claim_me/claim"):
                return 200, {"code": 123, "msg": "rejected"}
            return 404, {}

        with (
            patch.object(signin, "get", side_effect=fake_get),
            patch.object(signin, "post", side_effect=fake_post),
        ):
            _, out = signin.run_growth({}, "https://test.invalid")

        self.assertEqual(out["credits_gained"], 0)
        self.assertEqual(out["failures"], 2)
        self.assertEqual(out["report"].count("rejected"), 2)

    def test_growth_writes_require_usable_status_and_receipts(self):
        def fake_get(url, headers):
            if url.endswith("/buddy/travel/status"):
                return 200, {"data": {"state": "traveling"}}
            if url.endswith("/v2/activity/growth/tasks"):
                if headers.get("X-Client-Platform") == "miniprogram":
                    return 404, {}
                return 200, {"code": 123, "data": {"tasks": [
                    {"task_code": "rejected", "accept_status": "completed", "reward_credit": 50},
                ]}}
            if url.endswith("/activity/growth/tasks"):
                return 200, {"data": {"tasks": [
                    {"code": "locked", "status": "locked", "progress": {"current": 1, "target": 1}},
                    {"code": "declined", "status": "completed"},
                ]}}
            if url.endswith("/streak"):
                return 200, {"data": {"makeup_cards": 0}}
            return 404, {}

        def fake_post(url, headers, payload=None, **kwargs):
            if url.endswith("/check-gift-claimed"):
                return 200, {"data": {"active": True, "credit_num": 100}}
            if url.endswith("/compensation-status"):
                return 200, {"data": {"active": True, "claimed": False, "credit_num": 200}}
            if url.endswith("/claim-compensation"):
                return 200, {"raw": "<html>upstream error</html>"}
            return 400, {}

        with (
            patch.object(signin, "get", side_effect=fake_get),
            patch.object(signin, "post", side_effect=fake_post) as post,
        ):
            _, out = signin.run_growth({}, "https://test.invalid")

        writes = [call.args[0].removeprefix("https://test.invalid") for call in post.call_args_list]
        claims = [url for url in writes if url.endswith("/claim") or "/claim-" in url]
        self.assertEqual(claims, ["/activity/growth/tasks/declined/claim", "/billing/meter/claim-compensation"])
        self.assertEqual(out["credits_gained"], 0)

    def test_miniprogram_permission_denial_leaves_desktop_growth_running(self):
        for stage in ("accept", "claim"):
            def fake_get(url, headers):
                if url.endswith("/buddy/travel/status"):
                    return 200, {"data": {"state": "traveling"}}
                if url.endswith("/v2/activity/growth/tasks"):
                    tasks = []
                    if headers.get("X-Client-Platform") == "miniprogram":
                        tasks = [{"task_code": "first", "accept_status":
                                  "not_accepted" if stage == "accept" else "completed"},
                                 {"task_code": "second", "accept_status": "completed"}]
                    return 200, {"data": {"tasks": tasks}}
                if url.endswith("/streak"):
                    return 200, {"data": {"streak": {"days": 2}, "makeup_cards": 0}}
                return 404, {}

            def fake_post(url, headers, payload=None, **kwargs):
                if "/v2/activity/growth/tasks/" in url:
                    return 403, {}
                return 404, {}

            with (
                self.subTest(stage=stage),
                patch.object(signin, "get", side_effect=fake_get),
                patch.object(signin, "post", side_effect=fake_post) as post,
            ):
                code, out = signin.run_growth({}, "https://test.invalid")
                self.assertEqual((code, out.get("streak_days")), (0, 2))
                writes = [c for c in post.call_args_list if "/v2/activity/growth/tasks/" in c.args[0]]
                self.assertEqual(len(writes), 1)

    def test_optional_endpoints_offline_keep_poll_idle(self):
        def fake_get(url, headers):
            if url.endswith("/buddy/travel/status"):
                return 200, {"code": 0, "data": {"state": "traveling", "location": {"name": "咖啡馆"}, "arrive_at": 0, "server_now": 0}}
            if url.endswith("/v2/activity/growth/tasks"):
                if headers.get("X-Client-Platform") == "miniprogram":
                    return optional_http, {}
                return 200, {"code": 0, "data": {"tasks": []}}
            if url.endswith("/v2/activity/workbuddy/banner"):
                return 200, {"code": 12302, "msg": "activity is offline"}
            if url.endswith("/streak"):
                return 200, {"code": 0, "data": {"streak": {"days": 2}, "makeup_cards": 0}}
            if url.endswith("/redeem/summary"):
                return 200, {"code": 0, "data": {"starter_status": "locked", "advanced_status": "locked", "legendary_status": "locked"}}
            if url.endswith("/lottery/chances"):
                return 200, {"code": 0, "data": {"balance": 0}}
            if url.endswith("/energy"):
                return 200, {"code": 0, "data": {"balance": 5}}
            return 404, {}

        for optional_http in (401, 403, 404):
            with (
                self.subTest(http=optional_http),
                patch.object(signin, "get", side_effect=fake_get),
                patch.object(signin, "post", return_value=(404, {})),
            ):
                code, out = signin.run_growth({}, "https://copilot.tencent.com")
                if optional_http == 401:
                    self.assertEqual((code, out["result"]), (1, "AUTH_REJECTED"))
                else:
                    self.assertEqual((code, out["streak_days"]), (0, 2))
                    self.assertTrue(out["idle"])
                    self.assertEqual(out["credits_gained"], 0)



if __name__ == "__main__":
    unittest.main()
