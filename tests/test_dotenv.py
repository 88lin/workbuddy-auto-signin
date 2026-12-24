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
        self.clean = patch.dict(os.environ, {})
        self.clean.start()
        self.addCleanup(self.clean.stop)
        for key in list(os.environ):
            if key.startswith("WORKBUDDY_") or key in ("UNRELATED_TEST_VALUE", "1BAD"):
                del os.environ[key]

    def test_parse_supports_comments_quotes_export_and_inline_comments(self):
        self.path.write_text(
            "# comment\n"
            "\n"
            "WORKBUDDY_SIGNIN_LOG=plain\n"
            "export WORKBUDDY_SERVERCHAN_SENDKEY='single # not comment'\n"
            'WORKBUDDY_CAMPAIGN_CODES="line1\\nline2"\n'
            "WORKBUDDY_BUDGET_SECONDS=value # trailing comment\n"
            "not a valid line\n"
            "=missing-key\n"
            "1BAD=skip\n",
            encoding="utf-8",
        )
        self.assertEqual(signin._load_dotenv(str(self.path)), str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_SIGNIN_LOG"], "plain")
        self.assertEqual(os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"], "single # not comment")
        self.assertEqual(os.environ["WORKBUDDY_CAMPAIGN_CODES"], "line1\nline2")
        self.assertEqual(os.environ["WORKBUDDY_BUDGET_SECONDS"], "value")
        self.assertIsNone(os.environ.get("1BAD"))

    def test_quoted_values_allow_trailing_comments_and_reject_invalid_quotes(self):
        self.path.write_text(
            'WORKBUDDY_SIGNIN_LOG="one # inside" # trailing comment\n'
            "WORKBUDDY_SERVERCHAN_SENDKEY='two # inside' # trailing comment\n"
            'WORKBUDDY_CAMPAIGN_CODES="say \\"hi\\"" # trailing comment\n'
            'WORKBUDDY_BUDGET_SECONDS="unclosed\n'
            "WORKBUDDY_GROWTH_LOG_EMPTY='closed' garbage\n",
            encoding="utf-8",
        )
        signin._load_dotenv(str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_SIGNIN_LOG"], "one # inside")
        self.assertEqual(os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"], "two # inside")
        self.assertEqual(os.environ["WORKBUDDY_CAMPAIGN_CODES"], 'say "hi"')
        self.assertIsNone(os.environ.get("WORKBUDDY_BUDGET_SECONDS"))
        self.assertIsNone(os.environ.get("WORKBUDDY_GROWTH_LOG_EMPTY"))

    def test_invalid_value_does_not_stop_main_or_later_valid_config(self):
        self.path.write_bytes(
            b"WORKBUDDY_SIGNIN_LOG=bad\x00value\n"
            b"WORKBUDDY_SERVERCHAN_SENDKEY=valid\n"
        )
        os.environ["WORKBUDDY_ENV_FILE"] = str(self.path)
        with patch.object(signin, "_run", return_value=0) as run:
            self.assertEqual(signin.main(["silent"]), 0)
        run.assert_called_once_with("silent", None, None, False)
        self.assertIsNone(os.environ.get("WORKBUDDY_SIGNIN_LOG"))
        self.assertEqual(os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"], "valid")

    def test_empty_comment_and_literal_hash_are_distinct(self):
        self.path.write_text("WORKBUDDY_FEISHU_SECRET= # optional\n"
                             "WORKBUDDY_FEISHU_WEBHOOK=#literal\n", encoding="utf-8")
        signin._load_dotenv(self.path)
        self.assertEqual(os.environ["WORKBUDDY_FEISHU_SECRET"], "")
        self.assertEqual(os.environ["WORKBUDDY_FEISHU_WEBHOOK"], "#literal")

    def test_windows_paths_in_double_quotes_keep_backslashes(self):
        path = r"C:\temp\new folder\report.log"
        self.path.write_text('WORKBUDDY_SIGNIN_LOG="%s" # log\n' % path, encoding="utf-8")
        signin._load_dotenv(self.path)
        self.assertEqual(os.environ["WORKBUDDY_SIGNIN_LOG"], path)

    def test_oversized_file_is_ignored_instead_of_loading_a_partial_setting(self):
        self.path.write_bytes(b"WORKBUDDY_FEISHU_SECRET=first\n#" + b"x" * 65470
                              + b"\nWORKBUDDY_FEISHU_WEBHOOK=" + b"a" * 60)
        self.assertIsNone(signin._load_dotenv(self.path))
        self.assertIsNone(os.environ.get("WORKBUDDY_FEISHU_SECRET"))
        self.assertIsNone(os.environ.get("WORKBUDDY_FEISHU_WEBHOOK"))

    def test_only_supported_settings_are_loaded(self):
        self.path.write_text("UNRELATED_TEST_VALUE=other\nWORKBUDDY_UNKNOWN=other\n"
                             "WORKBUDDY_ENV_FILE=redirect.env\nWORKBUDDY_FEISHU_SECRET=valid\n",
                             encoding="utf-8")
        signin._load_dotenv(self.path)
        self.assertIsNone(os.environ.get("UNRELATED_TEST_VALUE"))
        self.assertIsNone(os.environ.get("WORKBUDDY_UNKNOWN"))
        self.assertIsNone(os.environ.get("WORKBUDDY_ENV_FILE"))
        self.assertEqual(os.environ["WORKBUDDY_FEISHU_SECRET"], "valid")

    def test_existing_environment_wins_over_dotenv(self):
        self.path.write_text("WORKBUDDY_SIGNIN_LOG=from-file\nWORKBUDDY_SERVERCHAN_SENDKEY=from-file\n",
                             encoding="utf-8")
        os.environ["WORKBUDDY_SIGNIN_LOG"] = "from-env"
        signin._load_dotenv(str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_SIGNIN_LOG"], "from-env")
        self.assertEqual(os.environ["WORKBUDDY_SERVERCHAN_SENDKEY"], "from-file")

    def test_missing_or_undecodable_file_is_ignored(self):
        self.assertIsNone(signin._load_dotenv(str(self.dir / "missing.env")))
        self.path.write_bytes(b"\xff\xfe\x00WORKBUDDY_SIGNIN_LOG=bad")
        self.assertIsNone(signin._load_dotenv(str(self.path)))
        self.assertIsNone(os.environ.get("WORKBUDDY_SIGNIN_LOG"))

    def test_env_file_override_is_used_by_default(self):
        self.path.write_text("WORKBUDDY_SIGNIN_LOG=override\n", encoding="utf-8")
        os.environ["WORKBUDDY_ENV_FILE"] = str(self.path)
        self.assertEqual(signin._load_dotenv(), str(self.path))
        self.assertEqual(os.environ["WORKBUDDY_SIGNIN_LOG"], "override")

    def test_main_loads_dotenv_before_running_action(self):
        self.path.write_text(
            "WORKBUDDY_FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/test-id\n"
            "WORKBUDDY_SIGNIN_LOG=loaded\n",
            encoding="utf-8",
        )
        os.environ["WORKBUDDY_ENV_FILE"] = str(self.path)
        seen = {}

        def fake_run(action, account, source, force):
            seen["webhook"] = os.environ.get("WORKBUDDY_FEISHU_WEBHOOK")
            seen["log"] = os.environ.get("WORKBUDDY_SIGNIN_LOG")
            return 0

        with patch.object(signin, "_run", side_effect=fake_run):
            self.assertEqual(signin.main(["auto"]), 0)
        self.assertEqual(seen["webhook"],
                         "https://open.feishu.cn/open-apis/bot/v2/hook/test-id")
        self.assertEqual(seen["log"], "loaded")


if __name__ == "__main__":
    unittest.main()
