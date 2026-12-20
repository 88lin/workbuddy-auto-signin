"""快照过期时自动续用本机当前登录凭据。

覆盖：重新登录后过期快照自动生效、无匹配凭据仍报 EXPIRED、
本机凭据同样过期时不续用、环境变量覆盖时只看指定文件。
全程用临时目录里的假凭据，不联网、不碰真实客户端数据。
"""

import json
import os
import tempfile
import time
import unittest
from unittest.mock import patch

import signin


UID_A = "aaaa1111-1111-4111-8111-111111111111"
UID_B = "bbbb2222-2222-4222-8222-222222222222"


def make_session(uid, token, expires_in_ms):
    return {
        "auth": {
            "accessToken": token,
            "domain": "www.workbuddy.cn",
            "expiresAt": int(time.time() * 1000) + expires_in_ms,
        },
        "account": {"uid": uid},
    }


def write_session(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


class CredentialRefreshTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name

    def run_status(self, snapshot_path, entry):
        # 用假的 _dispatch 代替真实网络请求，只验证凭据选择逻辑。
        with patch.object(signin, "_dispatch",
                          return_value=(0, {"result": "OK"}, True, [])):
            return signin._run_one_account("status", snapshot_path,
                                           entry["name"], entry)

    def test_expired_snapshot_uses_fresh_credential(self):
        """过期快照 + 本机有同 uid 的有效凭据 -> 自动续用，不报 EXPIRED。"""
        snap = os.path.join(self.dir, "snap.info")
        fresh = os.path.join(self.dir, "fresh.info")
        write_session(snap, make_session(UID_A, "oldtoken", -86400000))
        write_session(fresh, make_session(UID_A, "newtoken", 86400000))
        entry = {"name": "acct", "uid": UID_A}
        with patch.object(signin, "_auth_file_candidates", return_value=[fresh]):
            code, out, _, _ = self.run_status(snap, entry)
        self.assertEqual(0, code)
        self.assertEqual("OK", out["result"])

    def test_no_matching_fresh_credential_still_expires(self):
        """过期快照 + 本机凭据属于别的账号 -> 仍报 EXPIRED。"""
        snap = os.path.join(self.dir, "snap.info")
        fresh = os.path.join(self.dir, "fresh.info")
        write_session(snap, make_session(UID_A, "oldtoken", -86400000))
        write_session(fresh, make_session(UID_B, "othertoken", 86400000))
        entry = {"name": "acct", "uid": UID_A}
        with patch.object(signin, "_auth_file_candidates", return_value=[fresh]):
            code, out, _, _ = self.run_status(snap, entry)
        self.assertEqual(1, code)
        self.assertEqual("EXPIRED", out["result"])
        self.assertIn("未找到该账号更新后的登录态", out["report"])

    def test_expired_local_credential_not_reused(self):
        """过期快照 + 本机凭据也已过期 -> 不续用，仍报 EXPIRED。"""
        snap = os.path.join(self.dir, "snap.info")
        fresh = os.path.join(self.dir, "fresh.info")
        write_session(snap, make_session(UID_A, "oldtoken", -86400000))
        write_session(fresh, make_session(UID_A, "newtoken", -1000))
        entry = {"name": "acct", "uid": UID_A}
        with patch.object(signin, "_auth_file_candidates", return_value=[fresh]):
            code, out, _, _ = self.run_status(snap, entry)
        self.assertEqual(1, code)
        self.assertEqual("EXPIRED", out["result"])

    def test_uid_mismatch_snapshot_uses_fresh_credential(self):
        """快照身份被覆盖成别的 uid + 本机有该账号的有效凭据 -> 按账号 uid 续用。"""
        snap = os.path.join(self.dir, "snap.info")
        fresh = os.path.join(self.dir, "fresh.info")
        # 快照内容实际是 UID_B（被覆盖），但 entry 声明的账号是 UID_A。
        write_session(snap, make_session(UID_B, "wrongtoken", 86400000))
        write_session(fresh, make_session(UID_A, "newtoken", 86400000))
        entry = {"name": "acct", "uid": UID_A}
        with patch.object(signin, "_auth_file_candidates", return_value=[fresh]):
            code, out, _, _ = self.run_status(snap, entry)
        self.assertEqual(0, code)
        self.assertEqual("OK", out["result"])

    def test_uid_mismatch_without_fresh_credential_rejected(self):
        """快照身份不符 + 本机没有该账号的新登录态 -> 拒绝，且提示不要 bind --force。"""
        snap = os.path.join(self.dir, "snap.info")
        write_session(snap, make_session(UID_B, "wrongtoken", 86400000))
        entry = {"name": "acct", "uid": UID_A}
        with patch.object(signin, "_auth_file_candidates", return_value=[]):
            code, out, _, _ = self.run_status(snap, entry)
        self.assertEqual(1, code)
        self.assertEqual("AUTH_ERROR", out["result"])
        self.assertIn("不要对未登录的账号执行 bind --force", out["report"])

    def test_override_only_checks_specified_file(self):
        """设置 WORKBUDDY_AUTH_FILE 时，自动续用只看该环境变量指定的文件。"""
        snap = os.path.join(self.dir, "snap.info")
        designated = os.path.join(self.dir, "designated.info")
        other = os.path.join(self.dir, "other.info")
        write_session(snap, make_session(UID_A, "oldtoken", -86400000))
        write_session(designated, make_session(UID_A, "newtoken", 86400000))
        write_session(other, make_session(UID_A, "othertoken", 86400000))
        entry = {"name": "acct", "uid": UID_A}
        with patch.dict(os.environ, {"WORKBUDDY_AUTH_FILE": designated}):
            with patch.object(signin, "_auth_file_candidates", return_value=[other]):
                code, out, _, _ = self.run_status(snap, entry)
        self.assertEqual(0, code)
        self.assertEqual("OK", out["result"])


if __name__ == "__main__":
    unittest.main()
