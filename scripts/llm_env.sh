# shellcheck shell=bash
# Sourced by each platform. Plain URLs keep Claude Code's Messages protocol.
# Provider names and openai+https URLs use the bounded Chat Completions agent.
run_agent() {
  local platform=$1 folder=$2
  shift 2
  if [ "${LLM_CHAT:-}" = 1 ]; then
    python3 scripts/chat_agent.py "$platform" "$folder" "$1"
  else
    claude -p "$@"
  fi
}

# Spend less with Claude Code (docs/cheaper-models.md, "Where the money goes"):
# - an agent's turns come seconds apart, so the 5-minute prompt cache is enough;
#   the 1-hour one costs 2x the input price to write, the 5-minute one 1.25x
# - each request carries only the built-in tools the agents may use (AGENT_TOOLS),
#   not the dozen others Claude Code would describe on every turn
export FORCE_PROMPT_CACHING_5M="${FORCE_PROMPT_CACHING_5M:-1}"
AGENT_TOOLS="${AGENT_TOOLS:-Bash,Read,Write,Edit}"
unset LLM_CHAT
case "${LLM_BASE_URL:-}" in
  "") return 0 ;;
  http://*|https://*) ;;
  *)
    export LLM_BASE_URL MODEL
    MODEL=$(python3 scripts/llm_provider.py) || return 1
    unset CLAUDE_CODE_OAUTH_TOKEN ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN ANTHROPIC_BASE_URL
    export LLM_CHAT=1
    echo "Using Chat Completions model $MODEL"
    return 0 ;;
esac

if [ -z "${LLM_API_KEY:-}" ]; then
  echo "llm_base_url is set, but the LLM_API_KEY secret is empty" >&2
  return 1
fi
case "${MODEL:-}" in
  "" | sonnet | opus | haiku | default)
    echo "llm_base_url is set: put the provider's model name in the model input, not '${MODEL:-}'" >&2
    return 1 ;;
esac
export ANTHROPIC_BASE_URL="${LLM_BASE_URL%/}" ANTHROPIC_AUTH_TOKEN="$LLM_API_KEY" ANTHROPIC_API_KEY=""
unset CLAUDE_CODE_OAUTH_TOKEN
# Claude Code also sends small background requests (titles, summaries) to its
# "haiku" slot: the provider only knows MODEL, so every slot uses it
for v in ANTHROPIC_MODEL ANTHROPIC_DEFAULT_OPUS_MODEL ANTHROPIC_DEFAULT_SONNET_MODEL \
         ANTHROPIC_DEFAULT_HAIKU_MODEL CLAUDE_CODE_SUBAGENT_MODEL; do
  export "$v=$MODEL"
done
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 API_TIMEOUT_MS="${API_TIMEOUT_MS:-600000}"
llm_host=${LLM_BASE_URL#*://}; llm_host=${llm_host%%/*}
echo "Model $MODEL through ${llm_host##*@}"
