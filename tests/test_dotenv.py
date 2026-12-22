"""Project-local .env loading: parsing and precedence, no real credentials."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import signin


class DotenvTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.path = self.dir / ".env"
        keys = ("WORKBUDDY_ENV_FILE", "WORKBUDDY_TEST_ALPHA", "WORKBUDDY_TEST_BETA",
                "WORKBUDDY_TEST_GAMMA", "WORKBUDDY_TEST_DELTA", "WORKBUDDY_TEST_EPSILON",
                "WORKBUDDY_FEISHU_WEBHOOK", "WORKBUDDY_FEISHU_SECRET")
        self.clean = patch.dict(os.environ, {key: "" for key in keys})
        self.clean.start()
        self.addCleanup(self.clean.stop)
        for key in keys:
            os.environ.pop(key, None)

    def test_parse_supports_comments_quotes_export_and_inline_comments(self):
        self.path.write_text(
            "# comment\n"
            "\n"
            "WORKBUDDY_TEST_ALPHA=plain\n"
            "export WORKBUDDY_TEST_BETA='single # not comment'\n"
            'WORKBUDDY_TEST_GAMMA="line1\\nline2"\n'
            "WORKBUDDY_TEST_DELTA=value # trailing comment\n"
            "not a valid line\n"
            "=missing-key\n"
            "1BAD=skip\n",
            encoding="utf-8",
        )
        self.assertEqual(signin._load_dotenv(str(self.path)), str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_TEST_ALPHA"], "plain")
        self.assertEqual(os.environ["WORKBUDDY_TEST_BETA"], "single # not comment")
        self.assertEqual(os.environ["WORKBUDDY_TEST_GAMMA"], "line1\nline2")
        self.assertEqual(os.environ["WORKBUDDY_TEST_DELTA"], "value")
        self.assertNotIn("1BAD", os.environ)

    def test_quoted_values_allow_trailing_comments_and_reject_invalid_quotes(self):
        self.path.write_text(
            'WORKBUDDY_TEST_ALPHA="one # inside" # trailing comment\n'
            "WORKBUDDY_TEST_BETA='two # inside' # trailing comment\n"
            'WORKBUDDY_TEST_GAMMA="say \\"hi\\"" # trailing comment\n'
            'WORKBUDDY_TEST_DELTA="unclosed\n'
            "WORKBUDDY_TEST_EPSILON='closed' garbage\n",
            encoding="utf-8",
        )
        signin._load_dotenv(str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_TEST_ALPHA"], "one # inside")
        self.assertEqual(os.environ["WORKBUDDY_TEST_BETA"], "two # inside")
        self.assertEqual(os.environ["WORKBUDDY_TEST_GAMMA"], 'say "hi"')
        self.assertNotIn("WORKBUDDY_TEST_DELTA", os.environ)
        self.assertNotIn("WORKBUDDY_TEST_EPSILON", os.environ)

    def test_invalid_value_does_not_stop_main_or_later_valid_config(self):
        self.path.write_bytes(
            b"WORKBUDDY_TEST_ALPHA=bad\x00value\n"
            b"WORKBUDDY_TEST_BETA=valid\n"
        )
        os.environ["WORKBUDDY_ENV_FILE"] = str(self.path)
        with patch.object(signin, "_run", return_value=0) as run:
            self.assertEqual(signin.main(["silent"]), 0)
        run.assert_called_once_with("silent", None, None, False)
        self.assertNotIn("WORKBUDDY_TEST_ALPHA", os.environ)
        self.assertEqual(os.environ["WORKBUDDY_TEST_BETA"], "valid")

    def test_existing_environment_wins_over_dotenv(self):
        self.path.write_text("WORKBUDDY_TEST_ALPHA=from-file\nWORKBUDDY_TEST_BETA=from-file\n",
                             encoding="utf-8")
        os.environ["WORKBUDDY_TEST_ALPHA"] = "from-env"
        signin._load_dotenv(str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_TEST_ALPHA"], "from-env")
        self.assertEqual(os.environ["WORKBUDDY_TEST_BETA"], "from-file")

    def test_missing_or_undecodable_file_is_ignored(self):
        self.assertIsNone(signin._load_dotenv(str(self.dir / "missing.env")))
        self.path.write_bytes(b"\xff\xfe\x00WORKBUDDY_TEST_ALPHA=bad")
        self.assertIsNone(signin._load_dotenv(str(self.path)))
        self.assertNotIn("WORKBUDDY_TEST_ALPHA", os.environ)

    def test_env_file_override_is_used_by_default(self):
        self.path.write_text("WORKBUDDY_TEST_ALPHA=override\n", encoding="utf-8")
        os.environ["WORKBUDDY_ENV_FILE"] = str(self.path)
        self.assertEqual(signin._load_dotenv(), str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_TEST_ALPHA"], "override")

    def test_main_loads_dotenv_before_running_action(self):
        self.path.write_text(
            "WORKBUDDY_FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/test-id\n"
            "WORKBUDDY_TEST_ALPHA=loaded\n",
            encoding="utf-8",
        )
        os.environ["WORKBUDDY_ENV_FILE"] = str(self.path)
        seen = {}

        def fake_run(action, account, source, force):
            seen["webhook"] = os.environ.get("WORKBUDDY_FEISHU_WEBHOOK")
            seen["alpha"] = os.environ.get("WORKBUDDY_TEST_ALPHA")
            return 0

        with patch.object(signin, "_run", side_effect=fake_run):
            self.assertEqual(signin.main(["auto"]), 0)
        self.assertEqual(seen["webhook"],
                         "https://open.feishu.cn/open-apis/bot/v2/hook/test-id")
        self.assertEqual(seen["alpha"], "loaded")


if __name__ == "__main__":
    unittest.main()
