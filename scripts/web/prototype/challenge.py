"""A pixel-only task: each correct tap reveals a different target, then a random receipt."""
import contextlib
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from string import ascii_uppercase


@contextlib.contextmanager
def serve():
    rng = secrets.SystemRandom()
    targets = rng.sample([(x, y) for x in (65, 190, 310) for y in (180, 310, 460, 605)], 2)
    receipt = "".join(rng.choices(ascii_uppercase.replace("I", "").replace("O", ""), k=6))
    page = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<style>*{margin:0}canvas{display:block}</style><canvas></canvas><script>
const c=document.querySelector('canvas'),g=c.getContext('2d'), targets=TARGETS;
c.width=innerWidth;c.height=innerHeight;let n=0;
function draw(){g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);
g.fillStyle='#111';g.font='bold 24px sans-serif';
g.fillText(n===2?'Receipt: RECEIPT':'Tap the blue square',16,62);
if(n<2){let [x,y]=targets[n];g.fillStyle='#165dcb';g.fillRect(x-34,y-34,68,68)}}
c.onclick=e=>{if(n<2 && Math.abs(e.clientX-targets[n][0])<34 &&
Math.abs(e.clientY-targets[n][1])<34){n++;draw()}};draw()</script>"""
    payload = page.replace("TARGETS", json.dumps(targets)).replace("RECEIPT", receipt).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as site:
        thread = threading.Thread(target=site.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{site.server_port}/", receipt
        finally:
            site.shutdown()
            thread.join()
