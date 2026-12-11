"""Restricted simulator gestures. The active accessibility root must belong to the selected bundle's PID."""
import io
import json
import os
import re
import subprocess
import time


class IOS:
    def __init__(self, out):
        self.out = out
        self.udid = os.environ["UDID"]
        self.bundle = os.environ["APP_ID"]
        self.axe = os.environ["IOS_AXE"]
        self.display = self.call(self.axe, "--output", "json", "displays", "--udid", self.udid)
        self.display = json.loads(self.display)["data"]["result"]["activeScreen"]
        if self.display["role"] != "main":
            raise ValueError("only the Simulator's main display is supported")

    def call(self, *args, raw=False, stdin=None):
        p = subprocess.run(args, input=stdin, capture_output=True, timeout=35)
        if p.returncode:
            raise ValueError("simulator command failed")
        return p.stdout if raw else p.stdout.decode()

    def front(self):
        listing = self.call("/usr/bin/xcrun", "simctl", "spawn", self.udid, "launchctl", "list")
        m = re.search(r"^(\d+)\s+\S+\s+UIKitApplication:" + re.escape(self.bundle) + r"\[", listing, re.M)
        root = json.loads(self.call(self.axe, "describe-ui", "--udid", self.udid))
        if isinstance(root, list) and len(root) == 1:
            root = root[0]
        if (not m or not isinstance(root, dict) or root.get("role") != "AXApplication"
                or root.get("pid") != int(m[1])):
            raise ValueError("target app is not in front; use relaunch")
        return root

    def capture(self, number):
        from PIL import Image
        from color_filter import apply
        before = self.front()
        data = self.call("/usr/bin/xcrun", "simctl", "io", self.udid, "screenshot", "--type=png", "-", raw=True)
        root = self.front()
        if root["pid"] != before["pid"]:
            raise ValueError("app changed during capture")
        size = tuple(round(self.display[k]) for k in ("width", "height"))
        with Image.open(io.BytesIO(data)) as img:
            if size[0] <= 0 or size[1] <= 0 or abs(img.width / size[0] - img.height / size[1]) > .02:
                raise ValueError("app frame differs from Simulator viewport")
            apply(img.convert("RGB")).resize(size).save(self.out / (number + ".png"))
        labels = []
        def walk(el):
            f, label = el.get("frame") or {}, str(el.get("AXLabel") or el.get("title") or "")
            if el.get("type") not in ("Application", "Window") and f.get("width", 0) > 0 and len(labels) < 120:
                x, y = round(f["x"] + f["width"]/2), round(f["y"] + f["height"]/2)
                if 0 <= x < size[0] and 0 <= y < size[1] and (label or "Field" in str(el.get("type") or "")):
                    labels.append(f'{el.get("type", "")}: {label[:80]} centre=({x},{y})')
            for child in el.get("children") or []:
                walk(child)
        walk(root)
        (self.out / (number + ".ui.json")).write_text(json.dumps(dict(size=size,elements=labels), ensure_ascii=False))
        return f"Screen {number}: {size} points; tap using image coordinates.\n" + "\n".join(labels)[:5000]

    def action(self, kind, args):
        if kind == "relaunch":
            self.call("/usr/bin/xcrun", "simctl", "launch", "--terminate-running-process", self.udid, self.bundle)
            time.sleep(1)
            return
        root = self.front()
        w,h = (self.display[k] for k in ("width","height"))
        if kind in ("tap","swipe") and (not all(type(n) is int for n in args) or any(
                not (4 <= x < w-4 and 20 <= y < h-12) for x,y in zip(args[::2],args[1::2]))):
            raise ValueError("point outside app interaction area")
        screen = ["--input-mode","selected","--screen-id",str(self.display["id"]),"--screen-uuid",self.display["uuid"]]
        if kind == "tap":
            cmd = ["tap","-x",str(args[0]),"-y",str(args[1]),*screen]
        elif kind == "swipe":
            cmd = ["swipe","--start-x",str(args[0]),"--start-y",str(args[1]),"--end-x",str(args[2]),
                   "--end-y",str(args[3]),"--duration","0.4",*screen]
        elif kind == "back":
            # A horizontal swipe inside the app (no Home, URLs, or system buttons).
            cmd = ["swipe","--start-x","5","--start-y",str(int(h/2)),"--end-x",str(int(w*.75)),
                   "--end-y",str(int(h/2)),"--duration","0.4",*screen]
        elif kind == "type_text":
            text, = args
            if not text or len(text) > 160 or not text.isprintable():
                raise ValueError("use short printable synthetic text")
            self.call(self.axe, "type", "--stdin", "--udid", self.udid, stdin=text.encode())
            time.sleep(.4)
            return
        else:
            raise ValueError("unknown simulator action")
        self.call(self.axe, *cmd, "--udid", self.udid)
        time.sleep(.4)
