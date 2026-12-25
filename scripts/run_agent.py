"""Engine entry point. Legacy invocations keep their cwd, environment, streams and exit code."""
import argparse
import os
import subprocess

from agents import Mission, execute, engine_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("android", "ios", "web"))
    parser.add_argument("--model", default=os.environ.get("MODEL") or "sonnet",
                        help="Claude model, codex:MODEL, gemini:MODEL, opencode:PROVIDER/MODEL or goose:PROVIDER/MODEL")
    parser.add_argument("--turns", type=int, default=400)
    parser.add_argument("--prompt")
    parser.add_argument("--visual-probe", action="store_true")
    parser.add_argument("--auth", choices=("chatgpt", "api-key"))
    parser.add_argument("--out", help="new private run directory")
    parser.add_argument("--device", help="dedicated Android emulator serial or booted iOS Simulator UDID")
    parser.add_argument("--app-id")
    parser.add_argument("--persona")
    parser.add_argument("--app", help="built .app for iOS Simulator")
    parser.add_argument("--apk", help="install this artifact on the selected Android emulator")
    parser.add_argument("--fresh", action="store_true", help="reset only the selected application on the test device")
    args = parser.parse_args()
    try:
        isolated = args.model.startswith("mcp:") or args.model == "goose"
        args.model = args.model.removeprefix("mcp:")
        engine = engine_for(args.model)
        if isolated and engine == "claude":
            parser.error("expected an isolated CLI and explicit model id")
    except ValueError as exc:
        parser.error(str(exc))
    if engine != "claude":
        args.auth = args.auth or ("chatgpt" if engine == "codex" else "api-key")
        if engine != "codex" and args.auth != "api-key":
            parser.error(f"{engine} requires --auth api-key")
        if os.environ.get("LLM_BASE_URL"):
            parser.error("isolated runs do not accept llm_base_url")
        if args.platform in ("android", "ios") and args.device and not args.visual_probe:
            from mobile.run import run
            try:
                return run(args)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                parser.exit(1, f"Mobile run failed: {exc}\n")
        if args.platform != "web" or not args.visual_probe or not args.out or args.prompt:
            parser.error("use web --visual-probe --out NEW_DIR --model ENGINE:MODEL; for Android/iOS specify --device with --fresh, --app-id and --persona")
        from web.prototype.run import run
        try:
            return run(args.model.partition(":")[2], args.auth, args.out, engine=engine)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            parser.exit(1, f"Web probe failed: {exc}\n")
    if args.visual_probe or not args.prompt:
        parser.error("Claude exploration requires --prompt")
    return execute(Mission(args.platform, args.model, args.prompt, args.turns))


if __name__ == "__main__":
    raise SystemExit(main())
