"""WorkBuddy 活跃地图点亮脚本（独立于 signin.py 的附加组件）。

设计原则
--------
1. 不修改 signin.py 一个字：通过 import signin 复用它的凭据解密、HTTP 请求、
   JSON 输出等底层函数。上游更新 signin.py 后，只要这些底层函数签名不变，
   本文件无需改动。
2. 只做一件事：把「今天的活跃地图」点亮（活跃分 > 2，而不是「轻轻路过」），
   不碰签到、积分、成长中心领奖等任何 signin.py 已有逻辑。
3. 复用与 signin.py 完全一致的命令风格与 JSON 输出契约。

点亮原理（活跃分阈值 > 2 才算点亮，<= 2 只显示「轻轻路过」）：
  1) GET  {base}/v2/activity/growth/heatmap   读取今日活跃分；已点亮则直接结束。
  2) POST {base}/v2/report                    上报 1 条「已完成的桌面对话」事件
                                              （chat_request_send + chat_request_response）。
  3) 回读 heatmap；仍未点亮则换域名再上报一次。
  4) 仍不足：POST /v2/chat/completions        发一句真实短对话（max_tokens=64），等模型回复。
  5) 回读 heatmap 确认结果。

用法：
  python lightup.py                 # 点亮（输出到 stdout），支持 signin.py 的多账号轮转
  python lightup.py silent          # 同点亮，结果写日志文件（配合定时任务静默运行）
  python lightup.py status          # 仅查询今日活跃分与点亮状态，不写任何事件

风险提示：本脚本通过构造客户端事件/短对话来满足「完成一次对话」的活跃判定，
属于对官方规则的自动化模拟，请自行评估账号风险；当前 signin.py 作者刻意不做此事。
"""

import json
import os
import sys
import time
import uuid

import signin

# ---- 与 signin.py / 桌面端对齐的常量（上游客户端升级时改这里，通常无需动）----
GROWTH_PREFIX = "/v2/activity/growth"
REPORT_PATH = "/v2/report"
CHAT_COMPLETION_PATH = "/v2/chat/completions"
PASSBY_SCORE = 2                       # <= 2 分是「轻轻路过」，不算点亮
ACTIVITY_PROMPT = "你好，请只用一句话回答我。"
ACTIVITY_MAX_TOKENS = 64
ACTIVITY_CHAT_MODELS = ("deepseek-v4-flash", "hunyuan-chat")
CLIENT_VERSION = "5.8.3"               # 与桌面端上报的客户端版本一致
WEB_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
ALLOWED_API_BASES = (
    "https://www.codebuddy.cn",
    "https://copilot.tencent.com",
)
REPORT_BASES = ("https://copilot.tencent.com",)   # 桌面事件优先打这个域名
KNOWN_ACTIONS = ("light", "silent", "status")


# ---- 复用的 signin.py 底层：import 时即校验，缺函数给出明确提示 ----
_REQUIRED = ("credential_plan", "load_session_retry", "resolve_session", "build_headers",
             "session_endpoint", "get", "post", "dig", "emit", "_uid_hint", "AuthError",
             "AccountsError", "as_int", "credential_path", "find_auth_file")
_MISSING = [name for name in _REQUIRED if not hasattr(signin, name)]
if _MISSING:
    sys.stderr.write("lightup.py 依赖的 signin.py 函数缺失：%s\n请更新 signin.py 或本脚本。" %
                     ", ".join(_MISSING))
    raise SystemExit(3)


def _api_bases(preferred):
    return [b for b in (preferred,) + ALLOWED_API_BASES if b in ALLOWED_API_BASES and b not in (None,)] or list(ALLOWED_API_BASES)


def _dedup(seq):
    seen = set()
    out = []
    for item in seq:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def growth_base(preferred):
    """挑一个能打开 /streak 的域名，沿用 signin.py 已解析出的 endpoint。"""
    bases = _dedup(list(REPORT_BASES) + _api_bases(preferred))
    for base in bases:
        code, body = signin.get(base + GROWTH_PREFIX + "/streak", _HEADERS)
        if 200 <= code < 300:
            return base
        if code == 401:
            break
    return preferred


def _number(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    if isinstance(value, str):
        try:
            return float(value) if "." in value else int(value)
        except ValueError:
            return None
    return None


def today_score(body):
    """活跃地图涂色看 cells 里当天那格；没有格子时才退回 today.score。"""
    today_obj = signin.dig(body, "today")
    today = ""
    if isinstance(today_obj, dict):
        raw = today_obj.get("date")
        if isinstance(raw, str):
            today = raw[:10]
    elif isinstance(today_obj, str):
        today = today_obj[:10]
    cells = signin.dig(body, "cells")
    if isinstance(cells, list) and cells and today:
        for cell in cells:
            if not isinstance(cell, dict):
                continue
            raw = cell.get("date")
            if not isinstance(raw, str) or raw[:10] != today:
                continue
            number = _number(cell.get("score"))
            if number is None:
                number = _number(cell.get("count"))
            return 0 if number is None else number
        return 0
    if isinstance(today_obj, dict):
        return _number(today_obj.get("score"))
    return None


def is_lit(score):
    return score is not None and score > PASSBY_SCORE


def read_calendar(base):
    code, body = signin.get(base + GROWTH_PREFIX + "/heatmap", _HEADERS)
    if not (200 <= code < 300):
        return None, code
    return today_score(body), code


def conversation_events(uid, now_ms, conversation_id, request_id):
    """一次已完成的桌面对话：发送事件 + 成功回执。mode=craft 才会被算作对话。"""
    shared = {
        "timestamp": now_ms,
        "reportDelay": 0,
        "userId": uid,
        "conversationId": conversation_id,
        "requestId": request_id,
        "rootRequestId": request_id,
        "parentConversationId": conversation_id,
        "ideName": "WorkBuddy",
        "ideType": "WorkBuddy",
        "ideVersion": CLIENT_VERSION,
        "extName": "workbuddy-desktop",
        "extVersion": CLIENT_VERSION,
        "product": "SaaS",
        "timezone": "Asia/Shanghai",
        "presentAt": now_ms,
        "agentName": "default",
        "agentType": "conversation",
        "mode": "craft",
    }
    send = dict(shared, eventCode="chat_request_send", inputLength=len(ACTIVITY_PROMPT),
                requestModelId=ACTIVITY_CHAT_MODELS[0], requestModelName="DeepSeek V4 Flash",
                isPlan=False, isAutoExecuteTerminal=False, isAutoModify=False, codebaseEnable=False)
    response = dict(shared, eventCode="chat_request_response", isSuccessful=True,
                    finishReason="stop", toolCallCount=0)
    return [send, response]


def report_bodies(uid, now_ms, conversation_id, request_id):
    events = conversation_events(uid, now_ms, conversation_id, request_id)
    wrapped = {
        "common": {
            "userId": uid, "ideName": "WorkBuddy", "ideType": "WorkBuddy",
            "ideVersion": CLIENT_VERSION, "product": "SaaS", "timezone": "Asia/Shanghai",
            "mode": "craft", "extName": "workbuddy-desktop", "extVersion": CLIENT_VERSION,
        },
        "events": [dict(e) for e in events],
    }
    return [events, wrapped]


def _code_ok(body):
    code = body.get("code") if isinstance(body, dict) else None
    return code in (None, "", 0, 200)


def send_activity_report(uid, base):
    """上报 1 条桌面对话事件（不调用模型）。数组被拒时改试带 common 的信封。"""
    now_ms = int(time.time() * 1000)
    conversation_id = str(uuid.uuid4())
    request_id = "cmb-" + uuid.uuid4().hex
    last = "活跃事件没有发出"
    for payload in report_bodies(uid, now_ms, conversation_id, request_id):
        code, body = signin.post(base + REPORT_PATH, _HEADERS, payload=payload)
        if code in (401, 403):
            return False, "HTTP %d" % code
        if 200 <= code < 300 and _code_ok(body):
            return True, ""
        last = "HTTP %d" % code if _code_ok(body) else "HTTP %d code=%s" % (code, body.get("code"))
    return False, last


def _reply_text(body):
    parts = []
    if isinstance(body, dict):
        choices = body.get("choices")
        if isinstance(choices, list):
            for choice in choices:
                if not isinstance(choice, dict):
                    continue
                for key in ("delta", "message"):
                    chunk = choice.get(key)
                    if isinstance(chunk, dict) and isinstance(chunk.get("content"), str):
                        parts.append(chunk["content"])
        data = signin.dig(body, "data")
        if isinstance(data, dict):
            for key in ("reply", "content", "text"):
                if isinstance(data.get(key), str):
                    parts.append(data[key])
        for key in ("reply", "content", "text"):
            if isinstance(body.get(key), str):
                parts.append(body[key])
    return "".join(parts).strip()


def _chat(raw):
    """从 JSON 或 SSE 文本里判断有没有模型回复（回复正文不进日志）。"""
    text = (raw or "").strip()
    if text.startswith("{"):
        try:
            got = _reply_text(json.loads(text))
            if got:
                return got
        except (ValueError, TypeError):
            pass
    parts = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if not data or data == "[DONE]":
            continue
        try:
            parts.append(_reply_text(json.loads(data)))
        except (ValueError, TypeError):
            pass
    return "".join(parts).strip()


def send_web_conversation(uid, token, base):
    """发一句完整短对话并等到模型真的回复；一个字的提示只会得到「轻轻路过」。"""
    for model in ACTIVITY_CHAT_MODELS:
        payload = {
            "model": model, "stream": True, "max_tokens": ACTIVITY_MAX_TOKENS,
            "messages": [{"role": "user", "content": ACTIVITY_PROMPT}],
        }
        model_missing = False
        urls = [
            (base + CHAT_COMPLETION_PATH, False),
            ("https://www.codebuddy.cn" + CHAT_COMPLETION_PATH, False),
            ("https://copilot.tencent.com" + CHAT_COMPLETION_PATH, False),
            ("https://www.workbuddy.cn/console/chat/completions", True),
        ]
        for url, use_web in _dedup(urls):
            origin = url.split("/console/")[0] if "/console/" in url else url.split("/v2/")[0]
            headers = {
                "Authorization": "Bearer %s" % token,
                "Accept": "application/json, text/plain, */*",
                "Content-Type": "application/json",
                "User-Agent": WEB_USER_AGENT if use_web else "WorkBuddy/%s" % CLIENT_VERSION,
                "Origin": origin,
                "Referer": origin + "/",
                "X-User-Id": uid,
            }
            code, body = signin.post(url, headers, payload=payload)
            raw = body.get("raw", "") if isinstance(body, dict) else ""
            parsed = body if isinstance(body, dict) and "raw" not in body else {}
            if signin.as_int(signin.dig(parsed, "code"), 0) == 11102:
                model_missing = True
                break
            if code in (401, 403):
                continue
            if 200 <= code < 300 and _chat(raw or signin._dumps(body)) and _code_ok(parsed):
                return True, ""
        if model_missing:
            continue
    return False, "对话没有回复"


# 每轮开始时由 _run_one 设置，供上面的 HTTP 辅助函数复用 signin.py 已构造好的请求头。
_HEADERS = {}


def _run_one(auth_file, label=None, entry=None):
    """单账号点亮；返回 (code, out)。所有异常转成可汇报结果。"""
    if auth_file is None:
        return 1, {"result": "MISSING", "needs_attention": True,
                   "report": "该账号凭据副本已丢失，请重新登录后执行 bind --force"}

    global _HEADERS
    try:
        session = signin.load_session_retry(auth_file)
        session = signin.resolve_session(session)
        headers = signin.build_headers(session)
        endpoint = signin.session_endpoint(session)
        uid = session["account"]["uid"]
        token = session["auth"]["accessToken"]
    except signin.AuthError as e:
        return 1, dict(e.output(), needs_attention=True)
    except Exception as e:
        return 2, {"result": "ERROR", "needs_attention": True,
                   "report": "读取凭据失败（%s）" % type(e).__name__}

    _HEADERS = headers
    out = {"uid_hint": signin._uid_hint(uid)} if label else {}
    base = growth_base(endpoint)

    # 1) 读今日活跃分
    score, hcode = read_calendar(base)
    if score is None:
        out.update(result="ERROR", needs_attention=True,
                   report="活跃日历查询失败（HTTP %s）" % hcode)
        return 1, out
    out["today_score"] = score
    if is_lit(score):
        out.update(result="ALREADY", needs_attention=False,
                   report="活跃地图今日已点亮（活跃分 %s）" % score)
        return 0, out
    if 0 < score <= PASSBY_SCORE:
        out["note"] = "今日是「轻轻路过」"

    notes = []
    new_score = score

    # 2) 上报桌面对话事件（零 token）
    if score == 0:
        sent, info = send_activity_report(uid, base)
        notes.append("已上报桌面对话事件" if sent else "活跃事件失败：%s" % info)
        out["activity_report"] = {"sent": sent}
        read, _ = read_calendar(base)
        if read is not None:
            new_score = read
        # 3) 换域名再试一次
        if not is_lit(new_score):
            for extra in _dedup(list(REPORT_BASES) + list(ALLOWED_API_BASES)):
                if extra == base:
                    continue
                sent_more, _ = send_activity_report(uid, extra)
                if sent_more:
                    notes.append("已在备用域名上报桌面对话事件")
                    out["activity_report"] = {"sent": True}
                read, _ = read_calendar(base)
                if read is not None:
                    new_score = read
                if is_lit(new_score):
                    break

    # 4) 仍不足：一次真实短对话（极少量 token）
    if not is_lit(new_score):
        talked, info = send_web_conversation(uid, token, base)
        notes.append("已完成 1 次有回复的短对话" if talked else "对话未成功：%s" % info)
        out["web_conversation"] = {"sent": talked}
        read, _ = read_calendar(base)
        if read is not None:
            new_score = read

    out["final_score"] = new_score
    notes.append("上报后活跃分 %s" % new_score)
    if is_lit(new_score):
        out.update(result="LIT", needs_attention=False,
                   report="活跃地图今日已点亮（活跃分 %s）" % new_score)
        code = 0
    else:
        out.update(result="PASSBY", needs_attention=True,
                   report="活跃地图仍是「轻轻路过」（活跃分 %s）" % new_score)
        code = 1
    out["report"] += "；" + "；".join(notes)
    return code, out


def _status(auth_file, label=None, entry=None):
    """仅查询，不写任何事件。"""
    if auth_file is None:
        return 1, {"result": "MISSING", "needs_attention": True, "report": "凭据副本已丢失"}
    global _HEADERS
    try:
        session = signin.load_session_retry(auth_file)
        session = signin.resolve_session(session)
        headers = signin.build_headers(session)
        endpoint = signin.session_endpoint(session)
        uid = session["account"]["uid"]
    except signin.AuthError as e:
        return 1, dict(e.output(), needs_attention=True)
    except Exception as e:
        return 2, {"result": "ERROR", "needs_attention": True,
                   "report": "读取凭据失败（%s）" % type(e).__name__}
    _HEADERS = headers
    base = growth_base(endpoint)
    score, hcode = read_calendar(base)
    if score is None:
        return 1, {"result": "ERROR", "needs_attention": True,
                   "report": "活跃日历查询失败（HTTP %s）" % hcode}
    return 0, {"result": "LIT" if is_lit(score) else "NOT_LIT", "needs_attention": False,
               "today_score": score,
               "report": "活跃地图今日已点亮（活跃分 %s）" % score if is_lit(score)
                         else "活跃地图今日未点亮（活跃分 %s，需 >%s）" % (score, PASSBY_SCORE),
               "uid_hint": signin._uid_hint(uid)}


def _run(action):
    if action not in KNOWN_ACTIONS:
        print(json.dumps({"result": "ERROR", "needs_attention": True,
                          "report": "未知命令：%s（可用：%s）" %
                                    (action, " / ".join(KNOWN_ACTIONS))}, ensure_ascii=False))
        return 2
    try:
        contexts, warnings = signin.credential_plan(None, rotate=False)
    except signin.AccountsError as e:
        signin.emit({"result": "NO_AUTH", "needs_attention": True,
                     "report": getattr(e, "report", str(e))}, action)
        return 1

    results = []
    overall = 0
    for label, path, entry in contexts:
        try:
            code, out = (_status if action == "status" else _run_one)(path, label, entry)
        except Exception as e:
            code, out = 2, {"result": "ERROR", "needs_attention": True,
                            "report": "执行异常（%s）" % type(e).__name__}
        overall = overall or code
        row = {"account": label or "客户端当前登录", "result": out.get("result"),
               "report": out.get("report"), "needs_attention": out.get("needs_attention", False)}
        row.update({k: out[k] for k in ("today_score", "final_score", "uid_hint",
                                        "activity_report", "web_conversation", "note") if k in out})
        results.append(row)

    if len(results) == 1:
        # 单账号（含客户端当前登录）输出与 signin.py 一致，不带 account 外壳。
        single = results[0]
        final = {k: v for k, v in single.items() if k != "account"}
    else:
        final = {"result": "ALL", "total": len(results), "accounts": results,
                 "needs_attention": any(r.get("needs_attention") for r in results),
                 "report": "；".join("[%s] %s" % (r["account"], r["report"]) for r in results)}
    if warnings:
        final["warnings"] = warnings
    signin.emit(final, action)
    return overall


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    action = argv[0] if argv and not argv[0].startswith("-") else "light"
    return _run(action)


if __name__ == "__main__":
    raise SystemExit(main())
