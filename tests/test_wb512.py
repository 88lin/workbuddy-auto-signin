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

    def test_explicit_override_is_not_rewritten_even_if_versions_exists(self):
        self._make_version("5.12.1")
        with patch.dict(os.environ, {"WORKBUDDY_EXE": str(self.launcher)}):
            self.assertEqual(signin.find_workbuddy_runtime(), os.path.abspath(str(self.launcher)))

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


if __name__ == "__main__":
    unittest.main()
