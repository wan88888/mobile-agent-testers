"""Build a small bundle from one decrypted Web smoke result. Never upload run logs."""
import csv
import json
import re
from pathlib import Path


def clean(text):
    # Treat the model's output as untrusted text, including spreadsheet cells.
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]", "", text)
    text = re.sub(r"(?i)https?://\S+|[\w.+-]{1,128}@[\w.-]{1,253}\.[a-z]+|\b1[3-9]\d{9}\b|\bsk-[\w-]+", "[已隐藏]", text)
    return re.sub(r"(?im)\b(?:bearer|authorization|cookie|token|api[_ -]?key|password)\b.*", "[已隐藏]", text)


def cell(text):
    text = clean(text).strip()
    return "'" + text if text.startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")) else text


def read(path, limit):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("missing or unsafe file")
    return path.read_bytes()


def bundle(root, out, number, fixture):
    results = Path(root) / "amelie" / "results"
    data = results / "amelie"
    run = json.loads(read(results / "agent-output.json", 1000000))
    expected = "receipt_verified" if fixture else "site_checked"
    if (run.get("is_error") is not False or run.get("smoke") != expected
            or not 1 <= run["requests"] <= 5):
        raise ValueError("not a successful smoke test")
    info = json.loads(read(data / "findings.json", 200000))
    score, issues = info["score"], info["issues"]
    if type(score) is not int or not 0 <= score <= 10 or not isinstance(issues, list):
        raise ValueError("invalid findings")
    report = clean(read(data / "report.md", 100000).decode("utf-8")).strip()
    images = sorted(p for p in data.iterdir() if re.fullmatch(r"0[1-4]\.png", p.name))
    ids = [p.stem for p in images]
    if (not report or ids != ["%02d" % n for n in range(1, len(ids) + 1)]
            or len(ids) < (4 if fixture else 2)):
        raise ValueError("incomplete report")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    files = [out / f"web-{number}-report.txt", out / f"web-{number}-issues.csv"]
    rows = []
    for issue in issues:
        level, refs = issue["severity"], issue["screens"]
        if (level not in ("blocker", "major", "minor", "cosmetic") or not isinstance(refs, list)
                or not refs or not all(x in ids for x in refs)):
            raise ValueError("invalid evidence")
        rows.append([level, cell(issue["title"]), cell(issue["screen"]), ", ".join(x + ".png" for x in refs)])
    title = "内置自测" if fixture else "Web 冒烟测试"
    summary = (f"#{number} {title}完成，评分 {score}/10，发现 {len(rows)} 个疑似缺陷，"
               f"{len(images)} 张截图（按 01 起依次发送）。\n本次仅检查了实际访问的页面。")
    if rows:
        summary += "\n" + "\n".join(f"· {r[0]} {r[1][:80]}（{r[3][:40]}）" for r in rows[:3])
    files[0].write_text(summary + "\n\n" + report + "\n", encoding="utf-8")
    with files[1].open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["严重程度", "疑似缺陷", "页面", "截图编号"])
        writer.writerows(rows)
    for source in images:
        png = read(source, 8000000)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("invalid image")
        dest = out / source.name
        dest.write_bytes(png)
        files.append(dest)
    return summary, files
