"""Create a single offline HTML attachment from a decrypted Web smoke result."""
from base64 import b64encode
from html import escape
import json
from pathlib import Path
import re
from string import Template

LEVELS = {"blocker": "阻塞", "major": "严重", "minor": "一般", "cosmetic": "外观"}


def clean(text):
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]", "", text)
    text = re.sub(r"(?i)https?://\S+|[\w.+-]{1,128}@[\w.-]{1,253}\.[a-z]+|\b1[3-9]\d{9}\b|\bsk-[\w-]+", "[已隐藏]", text)
    return re.sub(r"(?im)\b(?:bearer|authorization|cookie|token|api[_ -]?key|password)\b.*", "[已隐藏]", text)


def read(path, limit):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
        raise ValueError("missing or unsafe file")
    return path.read_bytes()


def prose(text):
    # The model sees untrusted pages. Only render headings and paragraphs, never raw HTML.
    parts = []
    for block in re.split(r"\n\s*\n", text):
        heading = re.match(r"^#{1,6}\s+([^\n]+)\n?", block)
        if heading:
            parts.append(f"<h3>{escape(heading[1])}</h3>")
            block = block[heading.end():]
        if block.strip():
            parts.append(f"<p>{escape(block.strip())}</p>")
    return "".join(parts)


def findings_html(issues, data):
    if not issues:
        return ""
    rows = []
    used = set()
    for index, issue in enumerate(issues, 1):
        level, refs = issue["severity"], issue["screens"]
        if (level not in LEVELS or not isinstance(refs, list) or not refs
                or not all(isinstance(n, str) and re.fullmatch(r"0[1-4]", n) for n in refs)):
            raise ValueError("invalid evidence")
        title = escape(clean(issue["title"]).strip())
        screen = escape(clean(issue["screen"]).strip())
        if not title or not screen:
            raise ValueError("invalid finding")
        used.update(refs)
        links = " ".join(f'<a href="#shot-{n}">截图 {n}</a>' for n in sorted(set(refs)))
        rows.append(f'<article><span class="level {level}">{LEVELS[level]}</span>'
                    f'<h3>{index:02d} · {title}</h3><p>页面 · {screen}</p>{links}</article>')
    figures = []
    for n in sorted(used):
        png = read(data / f"{n}.png", 8000000)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("invalid image")
        encoded = b64encode(png).decode("ascii")
        figures.append(f'<figure id="shot-{n}"><figcaption>截图 {n} <a href="#issues">返回清单</a></figcaption>'
                       f'<img alt="截图 {n}" src="data:image/png;base64,{encoded}"></figure>')
    return ('<section id="issues"><h2>疑似缺陷清单</h2>' + "".join(rows) + '</section>'
            '<section><h2>截图证据</h2><div class="gallery">' + "".join(figures) + '</div></section>')


def build_report(root, out, number, fixture):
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
    if not report or type(number) is not int or number < 1:
        raise ValueError("incomplete report")
    outcome = f"{len(issues)} 个疑似缺陷" if issues else "未发现缺陷"
    template = Template(Path(__file__).with_name("report.html").read_text(encoding="utf-8"))
    html = template.substitute(number=number, title="内置自测" if fixture else "Web 冒烟测试",
                               score=score, outcome=outcome, state="review" if issues else "clear",
                               body=prose(report), details=findings_html(issues, data))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"TestHub-{number}-{outcome.replace(' ', '')}.html"
    target.write_text(html, encoding="utf-8")
    return target
