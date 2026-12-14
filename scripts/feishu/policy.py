"""Only trusted local configuration can supply a workflow input."""
import ipaddress
import re
import socket
import time
from urllib.parse import urlsplit

HELP = ("@我发送「自测」或「测试 https://已批准的网站」。\n"
        "发送「查询 12」「取消 12」「重测 12」管理自己在本群的任务。\n"
        "仅限公开页面，网址将提交到 GitHub，截图会发送给 DeepSeek 并回传本群。")


def check_url(url):
    # No credentials, query, fragment, encoded path, port, IP literal or local host.
    if not isinstance(url, str) or len(url) > 512 or not re.fullmatch(
            r"https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?:/[A-Za-z0-9._~/-]*)?", url):
        raise ValueError("invalid public HTTPS URL")
    parsed = urlsplit(url)
    if (parsed.hostname.endswith((".local", ".internal", ".localhost", ".lan"))
            or any(p in (".", "..") for p in parsed.path.split("/"))):
        raise ValueError("invalid host or path")


def public_host(url):
    addresses = socket.getaddrinfo(urlsplit(url).hostname, 443, type=socket.SOCK_STREAM)
    return bool(addresses) and all(ipaddress.ip_address(a[4][0]).is_global for a in addresses)


def validate(cfg):
    if not (re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_][A-Za-z0-9_.-]*", cfg["repo"])
            and re.fullmatch(r"cli_[a-zA-Z0-9]+", cfg["app_id"])
            and re.fullmatch(r"ou_[a-zA-Z0-9]+", cfg["bot_id"])
            and type(cfg["daily_limit"]) is int and 1 <= cfg["daily_limit"] <= 50
            and isinstance(cfg["groups"], dict) and cfg["groups"]):
        raise ValueError("invalid configuration")
    for chat, rule in cfg["groups"].items():
        if not (re.fullmatch(r"oc_[a-zA-Z0-9]+", chat)
                and isinstance(rule["users"], list) and rule["users"]
                and all(re.fullmatch(r"ou_[a-zA-Z0-9]+", u) for u in rule["users"])
                and isinstance(rule["urls"], list)):
            raise ValueError("invalid group")
        for url in rule["urls"]:
            check_url(url)
    return cfg


def allowed(cfg, chat, sender, url=""):
    group = cfg["groups"].get(chat)
    if not group or sender not in group["users"]:
        return False
    if not url or url in group["urls"]:
        return True
    # Browsers and Feishu may add a slash to the root. Keep all other paths exact.
    if re.fullmatch(r"https://[a-z0-9.-]+/?", url):
        root = url.rstrip("/")
        return root in group["urls"] or root + "/" in group["urls"]
    return False


def mention(event):
    """Return one explicit mention and the command, ignoring old/replayed traffic."""
    # lark-cli flattens both plain text and rich-text posts into content.
    if not isinstance(event, dict) or event.get("message_type") not in ("text", "post"):
        return
    if any(event.get(k) != v for k, v in {
            "type": "im.message.receive_v1", "chat_type": "group",
            "sender_type": "user"}.items()):
        return
    mentions = event.get("mentions")
    if not isinstance(mentions, list) or len(mentions) != 1 or not isinstance(mentions[0], dict):
        return
    at = mentions[0]
    for value, prefix in [(event.get("message_id"), "om"), (event.get("sender_id"), "ou"),
                          (event.get("chat_id"), "oc"), (at.get("id"), "ou")]:
        if not isinstance(value, str) or not re.fullmatch(prefix + r"_[a-zA-Z0-9_-]{1,128}", value):
            return
    content = event.get("content")
    stamp = str(event.get("create_time"))
    if (not re.fullmatch("[0-9]{13}", stamp) or abs(time.time() - int(stamp) / 1000) > 300
            or not isinstance(content, str) or len(content) > 800):
        return
    for token in (at.get("key"), "@" + str(at.get("name") or "")):
        if isinstance(token, str) and len(token) > 1:
            content = content.replace(token, "", 1)
    return at["id"], content.strip().rstrip("。！？")


def parse(text):
    if text in ("自测", "内置自测"):
        return "test", ""
    match = re.fullmatch(
        r"(?:请)?(?:帮我)?(?:测试|测)(?:一下)?(?:这个)?(?:网站|网页)?\s*[：:]?\s*"
        r"(https?://\S+?)(?:\s*这个(?:网站|网页))?", text)
    if match:
        try:
            check_url(match[1])
        except ValueError:
            return "invalid_url", None
        return "test", match[1]
    match = re.fullmatch(r"(查询|进度|取消|重测|重跑)\s*#?([1-9][0-9]{0,9})", text)
    if match:
        return {"取消": "cancel", "重测": "retry", "重跑": "retry"}.get(match[1], "status"), int(match[2])
    return "help", None
