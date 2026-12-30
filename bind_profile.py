"""把独立设备 profile 里登录的账号绑定/刷新为 signin.py 的账号快照。

用法（在 profile 窗口里登录成功后执行）：
  python bind_profile.py <账号名>

会到 profiles/acc-<账号名>/config/auth/ 下查找客户端写出的凭据文件，
执行等价于 `python signin.py bind <账号名> --from <凭据> --force` 的绑定。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import signin  # noqa: E402

AUTH_RELPATHS = (
    ("config", "auth", "workbuddy-desktop.info"),
    ("app", "auth", "workbuddy-desktop.info"),
)


def profile_auth_file(name):
    root = os.path.join(signin.profiles_root(), "acc-" + name)
    relpaths = getattr(signin, "PROFILE_AUTH_RELPATH", AUTH_RELPATHS[:1])
    for rel in tuple(relpaths) + tuple(r for r in AUTH_RELPATHS if r not in relpaths):
        path = os.path.join(root, *rel)
        if os.path.isfile(path):
            return path
    return None


def main():
    if len(sys.argv) != 2 or not signin._valid_account_name(sys.argv[1]):
        print("用法：python bind_profile.py <账号名>")
        print("先用 profiles/signin-<账号名>.cmd 启动客户端并登录该账号，再执行本命令")
        return 2
    name = sys.argv[1]
    path = profile_auth_file(name)
    if not path:
        print("未找到 profile 凭据：profiles/acc-%s/config/auth/workbuddy-desktop.info" % name)
        print("请先运行 profiles/signin-%s.cmd 并在该窗口完成登录，再重试本命令" % name)
        return 1
    out = signin.bind_account(name, source=path, force=True)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
