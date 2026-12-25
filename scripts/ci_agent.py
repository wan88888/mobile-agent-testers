"""Validate workflow dispatch, then stage the isolated agent's output for collect.sh."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from agents import engine_for
from agents.selection import select_model

ROOT = Path(__file__).resolve().parents[1]
WEB_PROBE = "local:visual-probe"


def plan(inputs):
    """Leave normal workflow requests, including custom providers, to the platform runners."""
    model = inputs.get("model") or "sonnet"
    probe = inputs.get("web_url") == WEB_PROBE
    deepseek = model == "codex:deepseek-flash" and not inputs.get("llm_base_url")
    if not (model.startswith(("mcp:", "goose:")) or model == "goose" or probe or deepseek):
        return None
    selector = model.removeprefix("mcp:")
    engine = select(dict(inputs, model=selector))
    if engine == "claude":
        raise ValueError("use mcp:codex:MODEL, mcp:gemini:MODEL, mcp:opencode:PROVIDER/MODEL or goose:PROVIDER/MODEL")
    return select_model(selector)


def select(inputs):
    model = inputs.get("model") or "sonnet"
    engine = engine_for(model)
    if engine == "claude":
        if inputs.get("web_url") == WEB_PROBE:
            raise ValueError("the local visual probe requires an explicit CLI prefix")
        return "claude"
    for name in ("llm_base_url", "bug_report", "replay_traces", "repair"):
        if inputs.get(name):
            raise ValueError(f"{name} is not supported by {engine} exploration")
    if inputs.get("brief", "AGENT_BRIEF.md") != "AGENT_BRIEF.md" or inputs.get("map", "none") != "none":
        raise ValueError("Custom briefs and maps require the standard workflow")
    web = (inputs.get("web_personas") or "none").strip()
    if web not in ("", "none") and (web != "amelie" or inputs.get("web_url") != WEB_PROBE):
        raise ValueError("The Web probe requires web_personas=amelie and web_url=local:visual-probe")
    if web == "amelie" and inputs.get("record_video") in (True, "true"):
        raise ValueError("video is not available in the Web probe")
    return engine


def record_facts(out, platform, persona, selected, rc):
    """Feed the standard CI policy and summary without copying raw CLI output."""
    results = out / "results"
    record = json.loads((results / "agent-run.json").read_text())
    status = record["status"]
    success = rc == 0 and status in ("finished", "verified")
    usage = record.get("usage") or {}
    summary = {"type": "result", "agent": selected.engine, "result": status,
               "subtype": "success" if success else "error", "is_error": not success,
               "num_turns": len(record.get("calls", [])), "usage": usage,
               "modelUsage": {selected.model: {"inputTokens": usage.get("input_tokens", 0),
                                               "outputTokens": usage.get("output_tokens", 0)}}}
    output = results / "agent-output.json"
    output.write_text(json.dumps(summary))
    env = {k: v for k, v in os.environ.items() if k in (
        "PATH", "HOME", "ANDROID_HOME", "FAIL_ON", "LOOP_LIMIT", "GITHUB_STEP_SUMMARY", "GITHUB_ACTIONS")}
    env["PROGRESS_LOG"] = str(results / "bridge-progress.jsonl")
    cmd = [sys.executable, str(ROOT / "scripts/run_facts.py"), str(results / persona),
           "--persona", persona, "--platform", platform, "--app-id", os.getenv("APP_ID", ""),
           "--agent-output", str(output)]
    policy_rc = subprocess.run(cmd, env=env).returncode
    return policy_rc or (0 if success else 1)


def run(platform):
    model, persona = os.environ["MODEL"].removeprefix("mcp:"), os.environ["PERSONA"]
    selected = select_model(model)
    if selected.engine == "claude" or platform not in ("android", "ios", "web"):
        raise ValueError("expected a supported platform and isolated CLI model")
    if os.environ.get("MAT_ENGINE") and os.environ["MAT_ENGINE"] != selected.engine:
        raise ValueError("CLI does not match the planned engine")
    key = selected.key
    if not os.environ.get(key):
        raise ValueError(f"configure the {key} Actions secret")
    with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"], prefix="mat-ci-") as tmp:
        out = Path(tmp) / "run"
        cmd = [sys.executable, str(ROOT / "scripts/run_agent.py"), platform, "--model", model,
               "--auth", "api-key", "--out", str(out)]
        if platform == "web":
            if persona != "amelie" or os.environ.get("WEB_URL") != WEB_PROBE:
                raise ValueError("only the local Web visual probe is supported")
            cmd += ["--visual-probe"]
        else:
            if platform == "android":
                serial = subprocess.check_output(["adb", "get-serialno"], text=True).strip()
                cmd += ["--apk", "app.apk"]
            else:
                serial = os.environ["UDID"]
                apps = list(Path("app").glob("**/*.app"))
                if len(apps) != 1:
                    raise ValueError("expected exactly one simulator .app")
                cmd += ["--app", str(apps[0])]
            cmd += ["--persona", persona, "--app-id", os.environ["APP_ID"], "--device", serial, "--fresh"]
        try:
            rc = subprocess.run(cmd).returncode
            if (out / "results/agent-run.json").is_file():
                facts_rc = record_facts(out, platform, persona, selected, rc)
                rc = rc or facts_rc
            elif rc == 0:
                raise ValueError("isolated CLI did not produce a run record")
            if rc == 0 and platform == "android" and os.environ.get("REPLAY_PATH") == "true":
                replay_env = {k:v for k,v in os.environ.items() if k in ("PATH","HOME","JAVA_HOME","ANDROID_HOME","LANG")}
                rc = subprocess.run([sys.executable, str(ROOT / "scripts/mobile/verify_android.py"),
                                     str(out), "--persona", persona, "--ecr", ".ecr"], env=replay_env).returncode
            return rc
        finally:
            # The existing encryption/upload and collect.sh expect results/<persona>/.
            # Keep diagnostics on failures too; never print raw model or browser logs.
            if (out / "results").is_dir():
                shutil.copytree(out / "results", "results", dirs_exist_ok=True)
            for name in ("sealed-evidence.json", "mission.txt", "browser.log"):
                if (out / name).is_file():
                    meta = Path("results/run-metadata")
                    meta.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(out / name, meta / name)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["plan"]:
            inputs = json.loads(os.environ["DISPATCH_INPUTS"])
            selected = plan(inputs)
            if selected:
                print("engine=" + selected.engine)
                print("key=" + selected.key)
        else:
            sys.exit(run(*sys.argv[1:]))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
