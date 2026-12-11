"""Engine entry point. Legacy invocations keep their cwd, environment, streams and exit code."""
import argparse
import os
import subprocess

from agents import Mission, execute, engine_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("android", "ios", "web"))
    parser.add_argument("--model", default=os.environ.get("MODEL") or "sonnet")
    parser.add_argument("--turns", type=int, default=400)
    parser.add_argument("--prompt")
    parser.add_argument("--visual-probe", action="store_true")
    parser.add_argument("--auth", choices=("chatgpt", "api-key"), default="chatgpt")
    parser.add_argument("--out", help="new private run directory")
    parser.add_argument("--device", help="dedicated Android emulator serial or booted iOS Simulator UDID")
    parser.add_argument("--app-id")
    parser.add_argument("--persona")
    parser.add_argument("--app", help="built .app for iOS Simulator")
    parser.add_argument("--apk", help="install this artifact on the selected Android emulator")
    parser.add_argument("--fresh", action="store_true", help="reset only the selected application on the test device")
    args = parser.parse_args()
    try:
        engine = engine_for(args.model)
    except ValueError as exc:
        parser.error(str(exc))
    if engine == "codex":
        if args.platform in ("android", "ios") and args.device and not args.visual_probe:
            if not args.model[6:] or os.environ.get("LLM_BASE_URL"):
                parser.error("Codex requires a model ID and no Anthropic endpoint")
            from mobile.run import run
            try:
                return run(args)
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                parser.exit(1, f"Mobile run failed: {exc}\n")
        if args.platform != "web" or not args.visual_probe or not args.out or not args.model[6:] or args.prompt:
            parser.error("use web --visual-probe --out NEW_DIR --model codex:MODEL; for Android/iOS specify --device with --fresh, --app-id and --persona")
        if os.environ.get("LLM_BASE_URL"):
            parser.error("llm_base_url is for Claude-compatible providers only")
        from web.prototype.run import run
        try:
            return run(args.model[6:], args.auth, args.out)
        except (ValueError, OSError) as exc:
            parser.exit(1, f"Web probe failed: {exc}\n")
    if args.visual_probe or not args.prompt:
        parser.error("Claude exploration requires --prompt")
    return execute(Mission(args.platform, args.model, args.prompt, args.turns))


if __name__ == "__main__":
    raise SystemExit(main())
