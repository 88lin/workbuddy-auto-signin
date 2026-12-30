#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
notify.py — WorkBuddy 定时任务的系统通知包装器（零 pip 依赖）

用法：
    pythonw notify.py <标签> <脚本> <action> [--always]

    pythonw notify.py 签到     signin.py  silent       --always
    pythonw notify.py 成长轮询 signin.py  silent-poll
    pythonw notify.py 活跃地图 lightup.py silent

原理：
    signin.py / lightup.py 的 silent* 模式把结果 JSON 写进 signin.log
    （pythonw 下 stdout 是黑洞，print 等于扔进垃圾桶）。本脚本在子进程
    启动前记录日志文件的字节偏移，运行结束后读取新增行、解析 JSON，
    再用 Windows Toast（PowerShell 内置 WinRT API）弹系统通知，
    最后原样透传子进程的退出码。

通知策略：
    - needs_attention=true / 子进程退出码非 0  → 一定弹（标"异常"）
    - --always                                 → 无论结果都弹（给每日签到用）
    - 默认                                     → 只在实际有动作时弹，
                                                 result=ALREADY（幂等跳过）静默
    这样一天正常只有 1~3 条通知，不会被 6 次轮询刷屏。

设计约束 / 假设：
    - 不修改 signin.py / lightup.py 一个字；上游更新本文件无需跟着改。
    - 不装任何 pip 包，Toast 用 PowerShell 5.1 内置的 WinRT API。
    - 假设上游 silent 模式继续把 JSON 以 "[时间] {json}" 写进 signin.log。
      若上游改了日志格式，最坏情况只是收不到通知，签到/点亮照常运行。
"""

import base64
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(ROOT, "signin.log")

# PowerShell 用环境变量接收标题/正文，避免命令行转义与中文编码问题。
TOAST_PS = r'''
$ErrorActionPreference = 'Stop'
$title = $env:WB_TOAST_TITLE
$msg   = $env:WB_TOAST_MSG
[void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(
    [Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$n = $t.GetElementsByTagName('text')
$n.Item(0).AppendChild($t.CreateTextNode($title)) | Out-Null
$n.Item(1).AppendChild($t.CreateTextNode($msg)) | Out-Null
$toast = [Windows.UI.Notifications.ToastNotification]::new($t)
$aumid = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($aumid).Show($toast)
'''

# 通知正文长度上限（Toast 单行显示，太长会被折叠）。
MAX_MSG = 180

# 子进程超时必须跟着「上游自己的时间预算」走，不能一刀切。
#
# signin.py 顶部把预算写死成：签到类 420 秒（上限 540）、轮询类 180 秒（上限 240）。
# 早先这里固定 300 秒，两个方向都会出问题：
#   - 签到：预算允许跑到 420 秒，却被 300 秒掐死 → 返回码 124，每天凌晨弹一条
#     「需处理」的假警报，而上游本来还能正常收尾。
#   - 轮询：计划任务时限是 5 分钟（300 秒），子进程 300 秒 + Toast 最多 20 秒
#     再加解释器启动，必然在写通知前就被任务计划强杀。
#
# 现在的取值留足余量：签到 480（任务时限 600）、轮询 260（任务时限 300，260+20+启动
# 仍有余量）。上游若调整预算，同步改这里；也可用环境变量整体覆盖。
ACTION_TIMEOUTS = {
    "auto": 480,
    "silent": 480,
    "growth": 480,
    "silent-poll": 260,
    "silent-growth": 260,
    "light": 260,
}
DEFAULT_TIMEOUT = 300
MIN_TIMEOUT = 30
MAX_TIMEOUT = 1200


def _timeout_for(action):
    """按 action 取子进程超时；WB_NOTIFY_TIMEOUT 可整体覆盖（非法值忽略）。"""
    raw = os.environ.get("WB_NOTIFY_TIMEOUT")
    if raw:
        try:
            value = int(str(raw).strip())
        except (TypeError, ValueError):
            value = 0
        if MIN_TIMEOUT <= value <= MAX_TIMEOUT:
            return value
    return ACTION_TIMEOUTS.get(action, DEFAULT_TIMEOUT)


def _toast(title, message):
    """弹一条 Windows Toast 通知。任何失败都吞掉——通知不该影响签到主流程。"""
    message = message.replace("\r", " ").replace("\n", " ")[:MAX_MSG]
    env = dict(os.environ)
    env["WB_TOAST_TITLE"] = title
    env["WB_TOAST_MSG"] = message
    try:
        enc = base64.b64encode(TOAST_PS.encode("utf-16le")).decode("ascii")
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", enc],
            env=env,
            capture_output=True,
            timeout=20,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except Exception:
        pass


def _log_size():
    try:
        return os.path.getsize(LOG)
    except OSError:
        return 0


def _read_new(offset):
    """读取 offset 之后新增的日志行，解析出 JSON dict 列表。"""
    try:
        with open(LOG, "rb") as f:
            f.seek(offset)
            data = f.read()
    except OSError:
        return []
    entries = []
    for line in data.decode("utf-8", "replace").splitlines():
        line = line.strip()
        if not line or "] " not in line:
            continue
        try:
            obj = json.loads(line.split("] ", 1)[1])
            if isinstance(obj, dict):
                entries.append(obj)
        except (ValueError, TypeError):
            continue
    return entries


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    label = argv[0]
    script = argv[1]
    action = argv[2]
    always = "--always" in argv[3:]

    before = _log_size()
    child = [sys.executable, os.path.join(ROOT, script), action]
    limit = _timeout_for(action)
    try:
        rc = subprocess.run(child, cwd=ROOT, timeout=limit).returncode
    except subprocess.TimeoutExpired:
        rc = 124
    except Exception:
        rc = 125

    entries = _read_new(before)
    out = entries[-1] if entries else None

    if not out:
        # silent-poll 空跑时不写日志，退出码 0 属于正常的"无事发生"，
        # 绝不能误判成 ERROR 去弹通知（否则一天 6 次轮询会刷屏假警报）。
        if rc != 0:
            _toast("WorkBuddy · %s（异常）" % label,
                   "【需处理】子进程退出码 %d，日志无新记录（可能在写日志前就失败了）" % rc)
        return rc

    needs = bool(out.get("needs_attention"))
    result = out.get("result", "ERROR")
    report = out.get("report") or "（无详情）"
    abnormal = needs or rc != 0
    should_notify = abnormal or always or result != "ALREADY"
    if should_notify:
        title = "WorkBuddy · %s%s" % (label, "（异常）" if abnormal else "")
        prefix = "【需处理】" if abnormal else ""
        _toast(title, prefix + report)

    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
