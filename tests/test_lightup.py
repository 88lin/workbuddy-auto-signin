"""Offline tests for lightup.py: score parsing, the >2 threshold, and the escalation ladder.

signin.py is replaced by a stub module before lightup is imported, so nothing here
touches the network or the real credential store. The point is to pin down two
behaviours that cost the user real tokens when they regress:

  * an already-lit day must return immediately without posting anything;
  * an unlit day must climb the ladder in order (report -> second domain -> one real
    short conversation) and stop as soon as the heatmap says lit.
"""

import importlib
import json
from pathlib import Path
import sys
import types
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TODAY = "2026-12-08"


class AuthError(Exception):
    def output(self):
        return {"result": "AUTH_ERROR", "needs_attention": True, "report": "凭据不可用"}


class AccountsError(Exception):
    report = "账号清单损坏"


def dig(obj, key):
    """Same envelope-tolerant lookup as the real signin.dig."""
    if isinstance(obj, dict):
        if key in obj and obj[key] is not None:
            return obj[key]
        for wrapper in ("data", "result", "resp", "response"):
            if isinstance(obj.get(wrapper), dict):
                found = dig(obj[wrapper], key)
                if found is not None:
                    return found
    return None


def heatmap(score):
    return {"today": {"date": TODAY, "score": score},
            "cells": [{"date": TODAY, "score": score},
                      {"date": "2026-12-07", "score": 9}]}


class FakeServer:
    """Records every POST; the heatmap hands out scores in the order it was given."""

    def __init__(self, scores, reply='data: {"choices":[{"delta":{"content":"你好"}}]}\n'):
        self.scores = list(scores)
        self.reply = reply
        self.posts = []
        self.gets = []

    def get(self, url, headers):
        self.gets.append(url)
        if url.endswith("/heatmap"):
            return 200, heatmap(self.scores.pop(0) if self.scores else 0)
        return 200, {}

    def post(self, url, headers, payload=None):
        self.posts.append({"url": url, "payload": payload})
        return 200, {"raw": self.reply}


def make_signin(server, accounts=(("home", "home.info", None),)):
    module = types.ModuleType("signin")
    module.AuthError = AuthError
    module.AccountsError = AccountsError
    module.dig = dig
    module.as_int = lambda v, default=0: default if v is None else int(v)
    module._uid_hint = lambda uid: (uid[:8] + "…") if uid else ""
    module._dumps = lambda obj: json.dumps(obj, ensure_ascii=False)
    module.credential_path = lambda: "fake.info"
    module.find_auth_file = lambda: "fake.info"
    module.credential_plan = lambda args, rotate=False: (list(accounts), [])
    module.load_session_retry = lambda path: {
        "account": {"uid": "440d73c0-1111-2222"},
        "auth": {"accessToken": "token"},
    }
    module.resolve_session = lambda session: session
    module.build_headers = lambda session: {}
    module.session_endpoint = lambda session: "https://copilot.tencent.com"
    module.get = server.get
    module.post = server.post
    module.emitted = []

    def emit(out, action):
        module.emitted.append({"out": out, "action": action})

    module.emit = emit
    return module


def load_lightup(server, accounts=(("home", "home.info", None),)):
    signin = make_signin(server, accounts)
    sys.modules["signin"] = signin
    sys.modules.pop("lightup", None)
    return importlib.import_module("lightup"), signin


class ScoreParsingTests(unittest.TestCase):
    def setUp(self):
        self.lightup, _ = load_lightup(FakeServer([]))

    def test_threshold_is_strictly_above_the_passby_score(self):
        # 服务端把 0/1/2 分都算「轻轻路过」，只有 >2 才涂色。
        self.assertFalse(self.lightup.is_lit(2))
        self.assertFalse(self.lightup.is_lit(0))
        self.assertTrue(self.lightup.is_lit(3))
        self.assertFalse(self.lightup.is_lit(None))

    def test_today_cell_wins_over_the_today_summary(self):
        body = {"today": {"date": TODAY, "score": 1},
                "cells": [{"date": TODAY, "score": 7}]}
        self.assertEqual(self.lightup.today_score(body), 7)

    def test_missing_today_cell_means_zero_not_none(self):
        body = {"today": {"date": TODAY, "score": 4},
                "cells": [{"date": "2026-12-06", "score": 4}]}
        self.assertEqual(self.lightup.today_score(body), 0)

    def test_summary_is_the_fallback_when_the_calendar_has_no_cells(self):
        self.assertEqual(self.lightup.today_score({"today": {"score": 3}}), 3)
        self.assertIsNone(self.lightup.today_score({}))

    def test_count_is_accepted_when_score_is_absent(self):
        body = {"today": {"date": TODAY}, "cells": [{"date": TODAY, "count": 5}]}
        self.assertEqual(self.lightup.today_score(body), 5)


class LightupFlowTests(unittest.TestCase):
    def test_already_lit_day_posts_nothing(self):
        server = FakeServer([5])
        lightup, signin = load_lightup(server)
        self.assertEqual(lightup._run("light"), 0)
        self.assertEqual(server.posts, [])
        out = signin.emitted[-1]["out"]
        self.assertEqual(out["result"], "ALREADY")
        self.assertEqual(out["today_score"], 5)
        self.assertFalse(out["needs_attention"])

    def test_unlit_day_climbs_report_then_second_domain_then_chat(self):
        # 读 4 次：初始 0 → 上报后 0 → 换域名再上报后 0 → 短对话后 5（点亮）
        server = FakeServer([0, 0, 0, 5])
        lightup, signin = load_lightup(server)
        self.assertEqual(lightup._run("light"), 0)
        urls = [p["url"] for p in server.posts]
        self.assertEqual(urls[0], "https://copilot.tencent.com/v2/report")
        self.assertEqual(urls[1], "https://www.codebuddy.cn/v2/report")
        self.assertIn("/v2/chat/completions", urls[2])
        self.assertEqual(len(urls), 3)
        out = signin.emitted[-1]["out"]
        self.assertEqual(out["result"], "LIT")
        self.assertEqual(out["final_score"], 5)
        self.assertTrue(out["activity_report"]["sent"])
        self.assertTrue(out["web_conversation"]["sent"])

    def test_still_unlit_after_everything_is_flagged_for_attention(self):
        server = FakeServer([0, 0, 0, 1])
        lightup, signin = load_lightup(server)
        self.assertEqual(lightup._run("light"), 1)
        out = signin.emitted[-1]["out"]
        self.assertEqual(out["result"], "PASSBY")
        self.assertTrue(out["needs_attention"])
        self.assertIn("轻轻路过", out["report"])

    def test_status_only_reads(self):
        server = FakeServer([1])
        lightup, signin = load_lightup(server)
        self.assertEqual(lightup._run("status"), 0)
        self.assertEqual(server.posts, [])
        self.assertEqual(len(server.gets), 2)   # /streak 探域名 + /heatmap
        out = signin.emitted[-1]["out"]
        self.assertEqual(out["result"], "NOT_LIT")
        self.assertIn("需 >2", out["report"])

    def test_missing_credential_snapshot_is_reported_not_raised(self):
        server = FakeServer([])
        lightup, signin = load_lightup(server, accounts=(("home", None, None),))
        self.assertEqual(lightup._run("light"), 1)
        out = signin.emitted[-1]["out"]
        self.assertEqual(out["result"], "MISSING")
        self.assertTrue(out["needs_attention"])
        self.assertEqual(server.posts, [])

    def test_unknown_action_is_rejected_without_touching_the_network(self):
        server = FakeServer([])
        lightup, _ = load_lightup(server)
        self.assertEqual(lightup._run("destroy"), 2)
        self.assertEqual(server.gets, [])
        self.assertEqual(server.posts, [])

    def test_multiple_accounts_are_summarised(self):
        server = FakeServer([5, 5])
        lightup, signin = load_lightup(server, accounts=(("home", "home.info", None),
                                                        ("work", "work.info", None)))
        self.assertEqual(lightup._run("light"), 0)
        out = signin.emitted[-1]["out"]
        self.assertEqual(out["result"], "ALL")
        self.assertEqual(out["total"], 2)
        self.assertEqual([row["account"] for row in out["accounts"]], ["home", "work"])


if __name__ == "__main__":
    unittest.main()
