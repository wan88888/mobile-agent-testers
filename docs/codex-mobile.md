# Codex mobile exploration

The same mobile commands support [OpenCode, Gemini CLI and Goose](agent-cli.md) with their own selectors and API keys.

The Android runner is for a **dedicated emulator**. It takes an installed package or a
prebuilt APK (Android SDK Build Tools `aapt2` verifies its package before installation). Build the app outside the model workspace. Use the current supported Codex
CLI and authentication setup from [the Web probe](codex-web.md); the Python environment
also needs Pillow. The existing Claude runners retain their original invocation.

Example (substitute the serial printed by `adb devices`):

```sh
python scripts/run_agent.py android --model codex:gpt-6.2-sol --auth chatgpt \
  --device emulator-5554 --app-id com.example.tinytodo --apk /path/to/demo.apk \
  --persona anna --fresh --out runs/android-blind-001
```

`--fresh` clears only the selected app's data before exploration. The runner sets the
persona's font scale and theme on the emulator; API level and locale come from the
device. `device.json` records what was actually used. The model receives the generic
QA mission and persona, current PNG and visible UI text. It cannot choose a package,
filesystem path or raw adb command. The bridge limits actions and checks the
foreground app. Android taps use **physical pixels**; the PNG is half size. Input is
limited to 40 printable ASCII characters per field, matching the existing replacement helper. Gestures cannot target visible status/navigation bars or the IME; use `back` to dismiss the keyboard. Known-bug lists, existing findings, traces and
source files are not input to the model.

The run writes `mission.txt`, private CLI events, an allowlist audit,
`results/agent-run.json` and `results/<persona>/` containing numbered images and XML,
a report, findings, device metadata, action log, trace and trace parameters.
`sealed-evidence.json` hashes the exploration artifacts before independent scoring.
Use a new output directory each time.

To verify the complete recorded path, keep the same emulator running. With the
project's pinned Explore-Compile-Replay checkout installed (`pnpm install
--frozen-lockfile`), Maestro, Java and Node available:

```sh
python scripts/mobile/verify_android.py runs/android-blind-001 --persona anna --ecr /path/to/explore-compile-replay
python scripts/mobile/verify_dashboard.py runs/android-blind-001  # uses Playwright Chromium
python scripts/dashboard.py runs/android-blind-001
```

Verification checks sealed evidence, reads the run through the Dashboard loader,
validates and compiles the trace, then replays with adb and Maestro bound to the same
serial. Replay starts with clean app data and runs with an isolated home and without
model credentials. `replay.json` and `acceptance.json` retain the verdict. A replay
pass means the recorded path was executable; agreement with a known bug needs a
separate evidence check.

## iOS Simulator

Use a dedicated booted iOS Simulator and a Release `.app` built for the Simulator
(with the JS bundle embedded for React Native). This local Codex driver uses
Xcode's simctl and AXe v2.2.0 (Homebrew formula `cameroncooke/axe/axe`). Check the UDID with
`xcrun simctl list devices booted`:

```sh
python scripts/run_agent.py ios --model codex:gpt-6.2-sol --auth chatgpt \
  --device YOUR-SIMULATOR-UDID --app-id com.example.tinytodo \
  --app /path/to/TinyTodo.app --persona clara --fresh --out runs/ios-blind-001
```

The host validates the bundle ID and Simulator platform, uninstalls only that app
if present, installs the specified build, applies text size and theme, and records
the actual runtime and locale. The model cannot select a device, bundle or gesture
command. The bridge compares the PID of the current accessibility root with the PID of the selected
bundle on the Simulator before gestures and before and after each screenshot. It rejects
control on a different foreground app. Taps and swipes are bound to the selected main
display and restricted to its interior; typing inserts at the cursor; back swipes from
the left and relaunch opens the bound app again without clearing its persisted data.
PNGs and taps use points, and PNGs remain available when the app exposes no accessibility
labels. The output includes UI element JSON, a Markdown report, findings and the Codex
event/tool audit. Android ECR replay is independent;
iOS does not emit an ECR trace. The existing Claude iOS runner still uses AXe.

To run the model-free iOS integration test, set `CODEX_IOS_TEST_UDID` to a dedicated
booted Simulator and run `python -m unittest discover -s tests -p test_codex_ios_simulator.py`.
It builds two tiny fixture bundles, compares pixels after a tap, switches foreground
applications, verifies that a tap and screenshot are refused, and checks relaunch.

## GitHub Actions: select the engine

In **Agent testers → Run workflow**, leave **model** at `sonnet` to keep Claude Code.
A Claude model name or Anthropic-compatible provider keeps the existing runner.
For isolated exploration enter `mcp:codex:<OpenAI model ID>` with the **OPENAI_API_KEY** Actions secret, or
`mcp:codex:deepseek-flash` with a DeepSeek key in **LLM_API_KEY**. Both use the same
`scripts/run_agent.py` adapter as local runs. For Codex leave `llm_base_url`
empty: the DeepSeek provider uses its fixed Responses endpoint and a catalog
that supports screenshots. For local DeepSeek runs use `--auth api-key` and
set `LLM_API_KEY`; no ChatGPT login or OpenAI key is needed. A model value of
`deepseek-flash` *without* the prefix still selects Claude Code and requires
the Anthropic-compatible URL. The planning step checks key presence, not validity. No
ChatGPT login is copied to the runner. Setup and artifact encryption keys are
still required as described in the README.

Example for one Android persona (use a branch containing these changes):

```sh
gh workflow run agent-testers.yml --ref YOUR_BRANCH \
  -f model=mcp:codex:gpt-6.2-sol -f android_personas=anna -f ios_personas=none \
  -f web_personas=none -f replay_path=true
```

iOS uses the same selector with `ios_personas`. For the local Web screenshot
challenge only, use `web_personas=amelie`, `web_url=local:visual-probe` and
set unwanted mobile platforms to `none`. Arbitrary Web URLs, custom briefs,
bug reproduction, map/repair and kept-trace campaigns use the [standard workflow](agent-cli.md).
Incompatible isolated combinations fail in planning. Isolated Android
`replay_path=true` fails the job on an incomplete replay. Build jobs never
receive model keys; only the selected provider's credential is supplied to the
agent step. Logs, captures, traces and reports follow the existing encrypted
artifact and `collect.sh` layout. The mission and evidence hashes for a CI run
are under `results/run-metadata/`.

For credential-free checks with the pinned CLI and Python dependencies installed:
`CODEX_KEY_TRANSPORT_TEST=1 python -m unittest discover -s tests -p test_codex_key_transport.py`
checks a synthetic bearer against a loopback endpoint, including a successful
stream with token counts and an HTTP 401. Neither test contacts OpenAI. The optional
`tests/integration/claude_loopback.py --device SERIAL --apk DEMO_APK --out NEW_RUN`
uses the installed Claude CLI, a local scripted Messages endpoint and a dedicated
Android emulator. It resets the Demo package; it does not contact or evaluate
a Claude model. Its report is labelled as a fixture.
