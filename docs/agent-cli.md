# Choose an agent CLI

## Standard GitHub Actions runs

In **Agent testers → Run workflow**, the **model** field selects the CLI.
All four standard runners support Android, iOS and real Web URLs. Their existing
[provider options](cheaper-models.md), prompts and workflow features still apply.

| CLI | Workflow model | Actions secret |
|---|---|---|
| Claude Code | `sonnet` (default), another Claude model or a provider model | `CLAUDE_CODE_OAUTH_TOKEN`, `ANTHROPIC_API_KEY` or `LLM_API_KEY` with a custom endpoint |
| Codex CLI | `codex` or `codex:MODEL` | `OPENAI_API_KEY` or `LLM_API_KEY` with a custom Responses endpoint |
| Gemini CLI | `gemini` or `gemini:MODEL` | `GEMINI_API_KEY` |
| OpenCode | `opencode:PROVIDER/MODEL` | `LLM_API_KEY` |

## Isolated MCP runs

For bounded mobile exploration, use **`goose:openai/gpt-4o`** or prefix an
explicit selector below with **`mcp:`** in Actions. For example,
`mcp:opencode:google/gemini-2.5-flash` uses the isolated OpenCode client with
`GEMINI_API_KEY`. A standard `opencode:google/gemini-2.5-flash` run uses
`LLM_API_KEY`. The two modes install their own tested CLI versions.

Locally, pass the selectors below directly to `scripts/run_agent.py --model`
or set `MODEL`. In Actions, `web_url=local:visual-probe` and
`codex:deepseek-flash` without a custom endpoint also select the isolated
adapter for compatibility. Use lowercase prefixes and a model that accepts
images and tool calls.

| CLI | Example selector | Environment variable or Actions secret | Tested CLI version |
|---|---|---|---|
| OpenCode | `opencode:openai/gpt-5` | `OPENAI_API_KEY` | 1.19.6 |
| OpenCode | `opencode:google/gemini-2.5-flash` | `GEMINI_API_KEY` | 1.19.6 |
| OpenCode | `opencode:anthropic/claude-sonnet-4-6` | `ANTHROPIC_API_KEY` | 1.19.6 |
| Codex CLI | `codex:gpt-5` | `OPENAI_API_KEY` or local ChatGPT login | 0.176.0-alpha.10 or 0.177.1 |
| Codex CLI | `codex:deepseek-flash` | `LLM_API_KEY` | 0.176.0-alpha.10 or 0.177.1 |
| Gemini CLI | `gemini:gemini-2.5-flash` | `GEMINI_API_KEY` | 0.73.0 |
| Goose | `goose:openai/gpt-4o` | `OPENAI_API_KEY` | 1.63.0 |
| Goose | `goose:anthropic/claude-sonnet-4-6` | `ANTHROPIC_API_KEY` | 1.63.0 |

OpenCode and Goose require the provider before the slash. Only providers in the
table are enabled. Model IDs may contain letters, numbers, dots, dashes and
underscores. Availability changes over time. The adapter checks the CLI version
because permission settings and event formats can change between releases.

## Local setup

On macOS or Linux, activate a Python 3.12 virtual environment outside the checkout.
Install only the CLI you want on your PATH. With Node.js 24 you can use
`npm install -g opencode-ai@1.19.6` or `npm install -g @google/gemini-cli@0.73.0`.
For Goose, extract the native CLI for your platform from the
[1.63.0 release](https://github.com/block/goose/releases/tag/v1.63.0).
For Codex, use the native executable and [Codex authentication instructions](codex-web.md).

Install the Python dependencies. Chromium is needed only for the Web probe.

```sh
python -m pip install -r scripts/web/prototype/requirements.txt pillow
PLAYWRIGHT_SKIP_BROWSER_GC=1 python -m playwright install --only-shell chromium
```

Set the selected key through your environment or secret manager. Leave
`LLM_BASE_URL` unset. OpenCode, Gemini CLI and Goose default to API-key auth.
Codex defaults to the local ChatGPT login. Pass `--auth api-key` to use a key
with Codex, including DeepSeek. Each command needs a new output directory.

```sh
python scripts/run_agent.py web --visual-probe --model opencode:openai/gpt-5 --out runs/web-001
python scripts/run_agent.py web --visual-probe --model goose:openai/gpt-4o --out runs/web-002
python scripts/run_agent.py web --visual-probe --model gemini:gemini-2.5-flash --out runs/web-003
python scripts/run_agent.py web --visual-probe --model codex:gpt-5 --auth api-key --out runs/web-004
```

For mobile, follow the [Android and iOS prerequisites](codex-mobile.md). Use a
dedicated emulator or Simulator. **`--fresh` clears the selected app's data.**
Substitute the device ID, app ID and build paths for your app.

```sh
python scripts/run_agent.py android --model gemini:gemini-2.5-flash \
  --device emulator-5554 --app-id com.example.tinytodo --apk /path/to/demo.apk \
  --persona anna --fresh --out runs/android-001

python scripts/run_agent.py ios --model goose:openai/gpt-4o \
  --device YOUR-SIMULATOR-UDID --app-id com.example.tinytodo --app /path/to/TinyTodo.app \
  --persona clara --fresh --out runs/ios-001
```

## Scope and results

All four prefixed clients use the same blind mobile mission, bounded MCP tools,
screenshot checks, report validation and Android trace generation. The Web probe
runs a local Chromium fixture only. It requires two visual taps, three distinct
frames and the correct random receipt. Use the standard workflow for arbitrary
Web URLs, custom briefs, bug reproduction, maps, repair and kept traces.
Isolated runs start with fresh app data and skip fixtures, setup briefs and
`TEST_ACCOUNT`. CI still records progress, applies `LOOP_LIMIT` and `FAIL_ON`,
and encrypts the results.

Each CLI runs from an empty directory with temporary state. The runner passes
the selected API key to the CLI and starts the device bridge with a separate
environment. OpenCode uses a deny-by-default tool policy. Gemini uses a scoped
MCP allowlist and an admin policy. Goose starts without the user's extension
profile and with only the device extension added. Its built-in skill loader may
still be listed. These are CLI controls, not an OS sandbox. Run trusted CLI
builds on dedicated machines. The model provider receives the mission, screenshots
and device tool results. Use synthetic data and keep raw events and reports private.

Inspect `results/agent-run.json` for engine, provider, model, CLI version, usage,
calls and status. A successful Web probe reports `verified`. A mobile run requires
`finished` and seals the evidence. Codex logs pre-tool decisions. The other clients
log successful MCP calls at the bridge without arguments. A zero exit code from
the CLI alone cannot pass the run.

## GitHub Actions and offline checks

Follow the [encryption setup](../README.md). When prompted for credentials, enter
`codex`, `gemini-cli`, `codex-deepseek` or `2` (Anthropic API key).
The `openai`, `gemini` and `deepseek` choices configure vision providers.
If a model secret
already exists, setup skips the prompt. Add other keys in Actions secrets.
The `LLM_API_KEY` secret is shared with standard OpenCode and custom endpoints. For
`codex:deepseek-flash` it must contain a DeepSeek key.
GitHub Actions installs the selected CLI. For a Web probe choose
`web_personas=amelie`, `web_url=local:visual-probe` and disable video.
Set unused platforms to `none`. Mobile selectors and Android replay follow the
[existing workflow options](codex-mobile.md#github-actions-select-the-engine).

To test one installed CLI without credentials, replace `opencode` with
`gemini`, `goose` or `codex` as needed.

```sh
MAT_CLI_TEST=opencode python -m unittest discover -s tests -p test_cli_web_transport.py -v
```

The test uses a real CLI, Chromium and MCP with scripted loopback responses.
It checks tool exposure, PNG transport, report submission and host verification.
It does not measure model performance or confirm access to a hosted model.
