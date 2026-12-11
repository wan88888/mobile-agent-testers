#!/usr/bin/env bash
# Install into the disposable runner. Call the native binary directly: the empty
# environment used for codex exec need not include the runner's Node installation.
set -euo pipefail
tools_dir="$RUNNER_TEMP/mat-codex-tools"
version=$(PYTHONPATH=scripts python3 -c 'from agents.codex import CLI_VERSION; print(CLI_VERSION)')
npm install --prefix "$tools_dir" --include=optional --no-audit --no-fund "@openai/codex@$version"
native=$(find "$tools_dir/node_modules/@openai" -type f -name codex -path '*/vendor/*' -print)
if [ ! -x "$native" ]; then
  echo "Missing native Codex CLI for $(uname -s)/$(uname -m) in @openai/codex@$version" >&2
  exit 1
fi
mkdir -p "$tools_dir/bin"
ln -sf "$native" "$tools_dir/bin/codex"
test "$("$native" --version)" = "codex-cli $version"
python3 -m venv "$tools_dir/venv"
"$tools_dir/venv/bin/python" -m pip install -q 'mcp==1.30.0' pillow
if [ "${1:-}" = web ]; then
  "$tools_dir/venv/bin/python" -m pip install -q -r scripts/web/prototype/requirements.txt
  "$tools_dir/venv/bin/python" -m playwright install --with-deps --only-shell chromium
fi
echo "$tools_dir/bin" >> "$GITHUB_PATH"
echo "$tools_dir/venv/bin" >> "$GITHUB_PATH"
