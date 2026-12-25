"""Claude Code command line; keep existing grants and result JSON unchanged."""
def command(model, tools, allowed, prompt=None, turns=None, exe="claude"):
    argv = [exe, "-p"]
    if prompt is not None:
        argv.append(prompt)
    argv += ["--model", model]
    if turns is not None:
        argv += ["--max-turns", str(turns)]
    return argv + ["--output-format", "json", "--tools", tools, "--allowedTools", allowed]


def exploration(platform, prompt, model, turns, tools):
    controls = ["adb"] if platform == "android" else [f"bash scripts/{platform}/gesture.sh"]
    commands = controls + [f"python3 scripts/{platform}/screen.py", f"python3 scripts/{platform}/type.py",
                           "sleep", "ls", "mkdir"]
    rules = [f"Bash({c}:*)" for c in commands]
    rules += [f"Read({p})" for p in ["AGENT_BRIEF.md", "briefs/**", "personas.json", "bug_report.md", "results/**"]]
    if platform != "web":  # Web historically grants Edit, not a separate Write rule.
        rules.append("Write(./results/**)")
    return command(model, tools, ",".join(rules + ["Edit(./results/**)"]), prompt, turns)
