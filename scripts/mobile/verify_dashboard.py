"""Exercise Show path in the exported Dashboard for a single-persona blind run."""
import argparse
import functools
import http.server
import json
from pathlib import Path
import sys
import threading

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dashboard


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def verify(run):
    site = run / "dashboard-export"
    dashboard.export([run], site)
    handler = functools.partial(Quiet, directory=str(site))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                page.locator("#help-close").click()
                page.get_by_role("button", name="Show path", exact=True).first.click()
                page.get_by_role("button", name="Hide path", exact=True).first.wait_for()
                edges = page.locator('svg.map-edges path[marker-end^="url(#map-arrow-"]').count()
                if edges < 1:
                    raise ValueError("no recorded persona path in rendered Dashboard")
                page.screenshot(path=run / "dashboard-path.png")
                browser.close()
        finally:
            server.shutdown()
    (run / "dashboard-verified.json").write_text(json.dumps({"edges": edges, "path_selected": True}))
    print(f"Dashboard path selected, {edges} edges")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    verify(parser.parse_args().run.resolve())
