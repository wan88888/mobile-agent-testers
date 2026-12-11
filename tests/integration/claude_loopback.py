"""Credential-free regression of the real Claude CLI tool loop on a dedicated Demo Android emulator."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from mobile.run import android_prepare


def run(args):
    out = args.out.resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    who = "anna"
    package = "com.example.tinytodo"
    target = out / "results" / who
    target.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="mat-claude-test-") as tmp:
        work = Path(tmp).resolve() / "session"
        work.mkdir()
        for name in ("scripts", "AGENT_BRIEF.md", "personas.json"):
            src = ROOT / name
            if src.is_dir():
                shutil.copytree(src, work / name, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(src, work / name)
        # Make results an ordinary directory within the CLI workspace, not a grant to an external path.
        folder = work / "results" / who
        folder.mkdir(parents=True)
        persona = next(p for p in json.loads((ROOT / "personas.json").read_text()) if p["id"] == who)
        device, settings = android_prepare(args.device, package, persona, args.apk)
        report = ("# Scripted transport regression (no model)\n\n01: Signup. 02: Form filled. "
                  "03: Task list after Continue. This fixture checks screenshot, path and report transport only.\n")
        def shell(cmd):
            return ("Bash", {"command":cmd, "description":"Exercise the Demo app"})
        def snap(n):
            return shell(f"python3 scripts/android/screen.py results/anna {n}")
        def tap(text, n):
            # Compute coordinates from the actual captured UI tree. Only the fixture reads it.
            def locate():
                tree = ET.parse(folder / (n + ".xml"))
                import re
                node = next(el for el in tree.iter("node") if text in (el.get("text"), el.get("content-desc")))
                a,b,c,d = map(int,re.findall(r"\d+",node.attrib["bounds"]))
                return shell(f"adb shell input tap {(a+c)//2} {(b+d)//2}")
            return locate
        seq = [snap("01"),tap("Name","01"),shell("python3 scripts/android/type.py Tester"),
               tap("Email","01"),shell("python3 scripts/android/type.py tester@example.com"),
               tap("Password","01"),shell("python3 scripts/android/type.py MapleGarden47"),
               shell("adb shell input keyevent KEYCODE_BACK"),snap("02"),tap("Continue","02"),snap("03"),
               ("Write", {"file_path":"results/anna/report.md", "content":report}),
               ("Write", {"file_path":"results/anna/findings.json", "content":json.dumps({"score":7,"issues":[]})})]
        progress = []
        errors = []
        class API(BaseHTTPRequestHandler):
            def log_message(self,*_):
                pass
            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path.split("?")[0] != "/v1/messages":
                    self.send_error(404); return
                messages=data["messages"]
                index = sum(1 for m in messages for c in (m.get("content") if isinstance(m.get("content"),list) else [])
                            if c.get("type")=="tool_result")
                if not data.get("tools"):
                    block={"type":"text","text":"Offline fixture"}
                elif index < len(seq):
                    try:
                        action=seq[index]() if callable(seq[index]) else seq[index]
                    except Exception as exc:
                        errors.append(type(exc).__name__);self.send_error(400);return
                    name,params=action
                    progress.append(name)
                    block={"type":"tool_use","id":f"toolu_{index:03}","name":name,"input":params}
                else:
                    block={"type":"text","text":"Offline fixture completed."}
                usage={"input_tokens":20,"output_tokens":8}
                stop="tool_use" if block["type"]=="tool_use" else "end_turn"
                msg={"id":f"msg_{index}","type":"message","role":"assistant","model":data["model"],
                     "content":[block],"stop_reason":stop,"stop_sequence":None,"usage":usage}
                if data.get("stream"):
                    start=dict(block)
                    if block["type"]=="tool_use":
                        start["input"]={}; delta={"type":"input_json_delta","partial_json":json.dumps(block["input"])}
                    else:
                        start["text"]="";delta={"type":"text_delta","text":block["text"]}
                    events=[("message_start",{"message":dict(msg,content=[],stop_reason=None)}),
                            ("content_block_start",{"index":0,"content_block":start}),
                            ("content_block_delta",{"index":0,"delta":delta}),("content_block_stop",{"index":0}),
                            ("message_delta",{"delta":{"stop_reason":stop,"stop_sequence":None},"usage":usage}),
                            ("message_stop",{})]
                    body="".join("event: "+name+"\ndata: "+json.dumps(dict(payload,type=name))+"\n\n" for name,payload in events).encode()
                else:
                    body=json.dumps(msg).encode()
                self.send_response(200);self.send_header("Content-Type","text/event-stream" if data.get("stream") else "application/json")
                self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
        with ThreadingHTTPServer(("127.0.0.1",0),API) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            home=Path(tmp)/"home";home.mkdir()
            env=dict(device,PATH=str(work/"scripts/android/shim")+":"+str(Path(sys.executable).parent)+":"+os.environ["PATH"],
                     HOME=str(home),RUNNER_TEMP=tmp,LANG="en_US.UTF-8",SHELL="/bin/bash",
                     ANDROID_HOME=os.environ["ANDROID_HOME"],ECR_ACTION_LOG=str(folder/"actions.tsv"),
                     CLAUDE_CONFIG_DIR=str(home/".claude"),CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
                     DISABLE_AUTOUPDATER="1",DISABLE_TELEMETRY="1",ANTHROPIC_API_KEY="offline-test-only",
                     ANTHROPIC_BASE_URL=f"http://127.0.0.1:{server.server_port}",
                     HTTP_PROXY="http://127.0.0.1:1",HTTPS_PROXY="http://127.0.0.1:1",NO_PROXY="127.0.0.1,localhost")
            try:
                with (out/"results/agent-output.json").open("w") as stdout,(out/"results/agent-errors.txt").open("w") as stderr:
                    result=subprocess.run([sys.executable,"scripts/run_agent.py","android","--model","sonnet",
                                           "--prompt","Exercise the local QA fixture and submit its report."],
                                          cwd=work,env=env,stdout=stdout,stderr=stderr,timeout=240)
                result.check_returncode()
                if errors or not (folder/"findings.json").is_file() or not (folder/"report.md").is_file():
                    raise ValueError(f"CLI did not finish the offline fixture ({len(progress)} scripted calls)")
                if "New task" not in (folder/"03.xml").read_text():
                    raise ValueError("the real emulator did not reach the task list")
                subprocess.run([sys.executable,"scripts/ecr_trace.py",str(folder),"--persona",who,"--app-id",package,
                                "--agent-output",str(out/"results/agent-output.json")],cwd=work,check=True)
            finally:
                server.shutdown()
                shutil.copytree(folder,target,dirs_exist_ok=True)
                (out/"fixture.json").write_text(json.dumps(dict(source="scripted loopback API; no AI model",tools=progress,
                    device=settings,errors=errors),indent=2))
                # Preserve portable paths in the recorder input when the disposable workspace goes away.
                log=target/"actions.tsv"
                if log.is_file():
                    log.write_text(log.read_text().replace(str(folder)+"/",str(target)+"/"))
    print("Real Claude CLI / scripted transport: completed")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device",required=True)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--apk",required=True,type=Path)
    run(parser.parse_args())
