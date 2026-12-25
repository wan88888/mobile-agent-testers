#!/usr/bin/env bash
# One-time setup of a testers repo (run it from the repo you created from this template):
#  1. creates the key pair that encrypts results (private half stays on this machine)
#  2. sets the ARTIFACT_PASSPHRASE secret
#  3. asks for a Claude token or a model provider key and stores it as a secret
#  4. commits and pushes the public key
set -euo pipefail
command -v gh >/dev/null || { echo "Install the GitHub CLI first: https://cli.github.com"; exit 1; }
command -v openssl >/dev/null || { echo "openssl is required"; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "Run: gh auth login"; exit 1; }
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo "Setting up agent testers for $REPO"
if [ "$(gh repo view --json visibility -q .visibility 2>/dev/null)" = PRIVATE ]; then
  echo "Note: $REPO is private. GitHub's runners are only free for public repos: here each macOS minute counts ten times against your Actions minutes."
fi

KEYDIR="$HOME/.mobile-agent-testers"; mkdir -p "$KEYDIR"; chmod 700 "$KEYDIR"
PRIV="$KEYDIR/${REPO//\//_}.pem"
if [ ! -f "$PRIV" ]; then
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out "$PRIV" 2>/dev/null
  chmod 600 "$PRIV"
  echo "Private key created: $PRIV (keep it safe, never commit it)"
fi
openssl pkey -in "$PRIV" -pubout -out results_public.pem

SECRETS=$(gh secret list --json name -q '.[].name' 2>/dev/null || true)
if ! grep -qx ARTIFACT_PASSPHRASE <<<"$SECRETS"; then
  openssl rand -hex 32 | gh secret set ARTIFACT_PASSPHRASE
  echo "Secret ARTIFACT_PASSPHRASE set"
fi
CHOICE=""
DEMO_ARGS=""
if ! grep -qxE 'CLAUDE_CODE_OAUTH_TOKEN|ANTHROPIC_API_KEY' <<<"$SECRETS"; then
  for provider in openai deepseek gemini kimi kimi-cn agnes; do
    NAME=$(printf '%s_API_KEY' "${provider//-/_}" | tr '[:lower:]' '[:upper:]')
    if grep -qx "$NAME" <<<"$SECRETS"; then CHOICE=$provider; break; fi
  done
  if [ -z "$CHOICE" ] && grep -qx LLM_API_KEY <<<"$SECRETS"; then CHOICE=existing; fi
  if [ -z "$CHOICE" ]; then
    echo
    echo "Model access"
    echo "  1) a Claude Pro/Max subscription: run 'claude setup-token' in another terminal and paste the token"
    echo "  2) an Anthropic API key (pay per token)"
    echo "  Or type a provider name: openai (ChatGPT API), deepseek, gemini, kimi, kimi-cn or agnes"
    echo "  For a CLI demo choose codex, gemini-cli or codex-deepseek (docs/agent-cli.md)"
    while :; do
      read -rp "Choose 1, 2 or a provider: " CHOICE
      case "$CHOICE" in
        1|2|openai|deepseek|gemini|kimi|kimi-cn|agnes|codex|gemini-cli|codex-deepseek) break ;;
        chatgpt) CHOICE=openai; break ;;
      esac
    done
  fi
  PREFIX="" KIND=""
  if [ "$CHOICE" = 1 ]; then
    NAME=CLAUDE_CODE_OAUTH_TOKEN PREFIX=sk-ant-oat KIND="token from claude setup-token"
    command -v claude >/dev/null || echo "Claude Code is not installed here: npm install -g @anthropic-ai/claude-code, then claude setup-token"
  elif [ "$CHOICE" = 2 ]; then
    NAME=ANTHROPIC_API_KEY PREFIX=sk-ant-api KIND="Anthropic API key"
  elif [ "$CHOICE" = codex ]; then
    NAME=OPENAI_API_KEY DEMO_ARGS=" -f model=codex:gpt-5"
  elif [ "$CHOICE" = gemini-cli ]; then
    NAME=GEMINI_API_KEY DEMO_ARGS=" -f model=gemini:gemini-2.5-flash"
  elif [ "$CHOICE" = codex-deepseek ]; then
    NAME=LLM_API_KEY DEMO_ARGS=" -f model=codex:deepseek-flash"
  elif [ "$CHOICE" = existing ]; then
    NAME=LLM_API_KEY
  else
    NAME=$(printf '%s_API_KEY' "${CHOICE//-/_}" | tr '[:lower:]' '[:upper:]')
    DEMO_ARGS=" -f llm_base_url=$CHOICE"
  fi
  if ! grep -qx "$NAME" <<<"$SECRETS"; then
    while :; do
      read -rsp "Paste it (hidden): " VALUE; echo
      VALUE=$(printf '%s' "$VALUE" | tr -d '[:space:]')
      if [ -z "$VALUE" ]; then echo "Nothing pasted, try again."; continue; fi
      case "$VALUE" in "$PREFIX"*) ;; *) echo "Warning: it does not start with $PREFIX, like a $KIND does." ;; esac
      if [ "$CHOICE" = 2 ] && command -v curl >/dev/null; then
        # free endpoint, no tokens used; the key goes through stdin, not the command line
        STATUS=$(printf 'x-api-key: %s\nanthropic-version: 2023-06-01\n' "$VALUE" |
          curl -s -m 15 -o /dev/null -w '%{http_code}' -H @- https://api.anthropic.com/v1/models || true)
        if [ "$STATUS" = 401 ] || [ "$STATUS" = 403 ]; then echo "Anthropic refused this key ($STATUS): paste another one."; continue; fi
        [ "$STATUS" = 200 ] && echo "Key checked with Anthropic."
      fi
      break
    done
    printf '%s' "$VALUE" | gh secret set "$NAME"
    unset VALUE
    echo "Secret $NAME set"
  fi
fi

if ! git diff --quiet -- results_public.pem 2>/dev/null || ! git ls-files --error-unmatch results_public.pem >/dev/null 2>&1; then
  git add results_public.pem && git commit -qm "Add results public key" && git push -q
  echo "Public key committed and pushed"
fi
if [ "$CHOICE" = existing ]; then
  echo "LLM_API_KEY already exists. Choose the matching provider and model in Agent testers."
  exit 0
fi
cat <<MSG

Done. Run the demo (2 Android + 2 iOS testers on the demo app, about 20 min):
  gh workflow run agent-testers.yml$DEMO_ARGS
Follow it:
  gh run watch
Then download and decrypt the reports:
  bash scripts/collect.sh \$(gh run list --workflow agent-testers.yml -L 1 --json databaseId -q '.[0].databaseId')
MSG
