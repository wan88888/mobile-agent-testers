"""Describe the fixed practice order from host evidence, never from model prose."""
import json
import re

# These are the only possible transitions in scripts/web/smoke.html.
ORDER = (
    ("Start a practice order", "Start", "开始练习订单"),
    ("Review your order", "Confirm", "确认订单"),
    ("Order confirmed", "Show receipt", "查看回执"),
    ("Receipt", "", "核对回执码"),
)


def practice_report(receipt, issues):
    """Call only after browser.py has verified the receipt following three taps."""
    lines = ["## Web 内置自测 · 练习订单", ""]
    for i, (_, button, title) in enumerate(ORDER[:-1], 1):
        lines.append(f"{i}. 点击 {button}，{title}（截图 {i:02d} → {i+1:02d}）。")
    lines.extend(["", f"浏览器已核对截图 04 中的回执码 {receipt}，校验通过。",
                  f"测试员报告了 {len(issues)} 条疑似问题。"])
    return "\n".join(lines)


def legacy_taps(progress):
    """Older runs logged screen text, not coordinates. Require both ends of each transition."""
    try:
        notes = [json.loads(line) for line in progress.splitlines() if line.strip()]
    except (ValueError, RecursionError):
        return []
    taps = []
    for i, (heading, button, _) in enumerate(ORDER):
        if i >= len(notes) or not isinstance(notes[i], dict):
            break
        texts = notes[i].get("texts")
        if (notes[i].get("nn") != f"{i+1:02d}" or not isinstance(texts, list)
                or heading not in texts or (button and button not in texts)):
            break
        if i:
            taps.append(dict(action="tap", args=[]))
    return taps


def evidence(output, findings, log, progress, ended):
    """Only return bounded UI fields. Never expose raw model actions or page texts."""
    mode = output.get("smoke")
    fixture = mode == "receipt_verified" or (not mode and log.get("fixture") is True)
    if not fixture and mode != "site_checked" and log.get("fixture") is not False:
        return None
    ok = (output.get("is_error") is False and output.get("subtype", "success") == "success"
          and ended in (None, "ok"))
    receipt = str(findings.get("receipt", ""))
    valid_code = bool(re.fullmatch("[0-9]{5}", receipt))
    verified = (fixture and ok and mode == "receipt_verified" and valid_code
                and (not log or (log.get("fixture") is True and log.get("verifiedReceipt") == receipt)))
    actions = log.get("actions") if log else (legacy_taps(progress) if fixture else [])
    steps = []
    for i, entry in enumerate(actions[:3] if isinstance(actions, list) else []):
        if not isinstance(entry, dict):
            break
        action, args = entry.get("action"), entry.get("args")
        step = dict(before=f"{i+1:02d}", after=f"{i+2:02d}")
        if action == "tap":
            if isinstance(args, list) and len(args) == 2 and all(type(n) is int and 0 <= n < 100000 for n in args):
                step["point"] = args
            elif log:
                break
            step.update(title=ORDER[i][2] if fixture else "点击页面", button=ORDER[i][1] if fixture else "")
        elif not fixture and action == "scroll" and args in (["up"], ["down"]):
            step.update(title="向上滚动" if args == ["up"] else "向下滚动", button="")
        else:
            break
        steps.append(step)
    return dict(fixture=fixture, steps=steps, inferred=not log and bool(steps),
                verified=verified, receipt=receipt if verified else "")
