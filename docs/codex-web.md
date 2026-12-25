# Codex Web visual probe

See [agent CLI setup](agent-cli.md) for OpenCode, Gemini CLI and Goose.

The existing Android, iOS and Web runners default to Claude Code and retain their
previous grants, prompts, output files and model selection. The common entry
point is `scripts/run_agent.py`. The Web probe runs **only a local
test fixture**, on an emulated Pixel 7 in Chromium. In GitHub Actions, select
`mcp:codex:<model>`, `web_personas=amelie` and `web_url=local:visual-probe` to run
the same probe. To test your own site, use the standard `codex:<model>` workflow with its HTTP(S) URL. See [mobile exploration and CI configuration](codex-mobile.md).

Use a POSIX machine and Python 3.10+ for the optional MCP/Playwright dependencies.
Create a virtual environment outside the repo, activate it, and install:

```sh
python -m pip install -r scripts/web/prototype/requirements.txt
PLAYWRIGHT_SKIP_BROWSER_GC=1 python -m playwright install --only-shell chromium
```

The adapter accepts `codex-cli 0.176.0-alpha.10` (pinned in Actions) and `codex-cli 0.177.1`.
The hook and permission profile are version-specific. Requalify them before
enabling another CLI build. Choose a vision-capable model available to your account.

```sh
codex login status
python scripts/run_agent.py web --visual-probe --model codex:gpt-6.2-sol \
  --auth chatgpt --out runs/web-vision-001
```

For API billing, provide `OPENAI_API_KEY` via your environment/secret manager and
choose `--auth api-key`. The key goes only to Codex as `CODEX_API_KEY`. The ChatGPT
path needs a file-backed local `codex login`; keyring-only logins are not supported
by this prototype. It references the existing credential through a temporary link,
without reading its contents. Each run starts with an empty working directory and
a temporary CLI home. User config, plugins and workspace instructions are not
imported. The browser and MCP bridge receive their own environment without model
keys. A minimal filesystem profile, disabled shell/search/other tools, and a
pre-tool allowlist limit actions. The invocation trusts only its generated hook;
do not run the prototype from a checkout in which these scripts are untrusted.

A fresh canvas displays two randomly positioned targets in succession. Each tap
returns a PNG from the existing browser driver in CSS pixels. No DOM text,
target coordinates, or expected receipt is supplied to the model. The bridge
accepts only observe, bounded tap and finish; the host chooses filenames, caps
actions and validates issue evidence. The host checks the final random receipt
after the CLI exits. `verified` is the success status; a successful CLI exit alone
is insufficient. This is a test of visual interaction, not a Demo App bug benchmark.

Use a **new** output directory for each run. It contains
`results/amelie/{01.png,...,report.md,findings.json,actions.jsonl}`,
`results/agent-run.json` (status, model, usage and tool call summary), and private
raw CLI output and browser diagnostics. Raw events may include image data and
report text; do not publish them. Ctrl-C, SIGTERM or an idle/total timeout stops
the run. No GitHub access or upload is needed.

For a model-free integration check, install Pillow in the same environment and
run `CODEX_WEB_TRANSPORT_TEST=1 python -m unittest discover -s tests -p test_codex_web_transport.py`.
This exercises the real Chromium and stdio MCP transport, taps two targets from
their returned pixels, and submits a deliberately wrong receipt. The test passes
only if the host rejects the run. It complements the real-model probe above.
