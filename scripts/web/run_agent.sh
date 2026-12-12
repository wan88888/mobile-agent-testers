#!/usr/bin/env bash
# Starts the persona's mobile browser (scripts/web/browser.py) on the site, then hands it
# to the selected agent. The agent's output goes to results/ (encrypted later), never to the public log.
set -uo pipefail
# Resolve the provider before starting Playwright, including for local runs.
# shellcheck disable=SC1091
source scripts/llm_env.sh || exit 1
if [ "${WEB_SMOKE:-}" = 1 ]; then
  [ "${LLM_CHAT:-}" = 1 ] || { echo "Web smoke needs a Chat Completions provider" >&2; exit 1; }
  export WEB_URL="${WEB_URL:-about:blank}"
  export PERSONA="${PERSONA:-amelie}" WEB_DEVICE="${WEB_DEVICE:-Pixel 7}"
  export DEVICE="${DEVICE:-Pixel 7}" LOCALE="${LOCALE:-fr-FR}" BRIEF=AGENT_BRIEF.md
fi
: "${WEB_URL:?web_url missing}" "${PERSONA:?}"
export WEB_PORT="${WEB_PORT:-9333}"
mkdir -p "results/$PERSONA"
LOG="${RUNNER_TEMP:-/tmp}/browser-$PERSONA.log"
# Keep model credentials out of the browser and its child processes.
(
  unset CLAUDE_CODE_OAUTH_TOKEN ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN LLM_API_KEY
  unset OPENAI_API_KEY DEEPSEEK_API_KEY GEMINI_API_KEY KIMI_API_KEY KIMI_CN_API_KEY AGNES_API_KEY
  exec python3 scripts/web/browser.py serve
) > "$LOG" 2>&1 &
BROWSER=$!
# However the script ends: close the browser (writes the video, if any), free the port
stop_browser() {
  python3 scripts/web/browser.py stop >/dev/null 2>&1
  for _ in $(seq 1 30); do kill -0 "$BROWSER" 2>/dev/null || return 0; sleep 1; done
  kill "$BROWSER" 2>/dev/null
}
trap stop_browser EXIT
for _ in $(seq 1 90); do
  python3 scripts/web/browser.py ping >/dev/null 2>&1 && break
  kill -0 "$BROWSER" 2>/dev/null || break
  sleep 1
done
# Our own browser must answer: a busy port stops its start, and the key of another run is refused
if ! kill -0 "$BROWSER" 2>/dev/null || ! python3 scripts/web/browser.py ping >/dev/null 2>&1; then
  echo "The browser did not start (its log stays private: $LOG)"; exit 1
fi
A11Y=""
[ "${REDUCE_MOTION:-false}" = true ] && A11Y="$A11Y, reduce motion on"
[ "${INCREASE_CONTRAST:-false}" = true ] && A11Y="$A11Y, increased contrast on"
if [ -n "${COLOR_FILTER:-}" ]; then
  export COLOR_FILTER
  A11Y="$A11Y, color filter $COLOR_FILTER (your screenshots show the colors as a person with $COLOR_FILTER sees them: report what can only be told apart by color, not the changed colors themselves)"
fi
# The agent (another model API if llm_base_url is set). A website is untrusted input that can talk to the agent
# (page text, console errors), so Read is scoped to the files the briefs name (not the whole workspace:
# .git/config or local files may hold credentials), and writes stay under results/.
run_agent web "results/$PERSONA" "Read $BRIEF and personas.json, then do the mission until the final report. PERSONA=$PERSONA PLATFORM=web URL=$WEB_URL. Device: $DEVICE, theme ${THEME:-light}${A11Y}, language $LOCALE. The site is already open in the phone's browser: use the commands of the brief directly. Report anything that does not fit this screen (cut text, off-screen buttons, content under fixed bars, sideways scrolling, broken layout)." \
  --model "${MODEL:-sonnet}" --max-turns 400 --output-format json \
  --tools "$AGENT_TOOLS" --allowedTools "Bash(bash scripts/web/gesture.sh:*),Bash(python3 scripts/web/screen.py:*),Bash(python3 scripts/web/type.py:*),Bash(sleep:*),Bash(ls:*),Bash(mkdir:*),Read(AGENT_BRIEF.md),Read(briefs/**),Read(personas.json),Read(bug_report.md),Read(results/**),Edit(./results/**)" \
  > results/agent-output.json 2> results/agent-errors.txt
CODE=$?
python3 scripts/agent_status.py results/agent-output.json results/agent-errors.txt "$PERSONA" || true
stop_browser
trap - EXIT
echo "Agent finished (exit $CODE), $(find "results/$PERSONA" -type f | wc -l) files"
if [ "${LLM_CHAT:-}" = 1 ]; then exit "$CODE"; fi
