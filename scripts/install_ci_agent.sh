#!/usr/bin/env bash
# Only install the selected CLI. No model credentials are needed in this step.
set -euo pipefail
engine=${MAT_ENGINE:-codex}
tools_dir="$RUNNER_TEMP/mat-agent-tools"
mkdir -p "$tools_dir/bin"
case "$engine" in
  codex)
    version=$(PYTHONPATH=scripts python3 -c 'from agents.codex import CLI_VERSION; print(CLI_VERSION)')
    npm install --prefix "$tools_dir" --include=optional --no-audit --no-fund "@openai/codex@$version"
    native=$(find "$tools_dir/node_modules/@openai" -type f -name codex -path '*/vendor/*' -print)
    if [ ! -x "$native" ]; then
      echo "Missing native Codex CLI for $(uname -s)/$(uname -m) in @openai/codex@$version" >&2
      exit 1
    fi
    ln -sf "$native" "$tools_dir/bin/codex"
    test "$("$native" --version)" = "codex-cli $version"
    ;;
  opencode|gemini|goose)
    version=$(PYTHONPATH=scripts python3 -c 'import sys; from agents.clients import VERSIONS; print(VERSIONS[sys.argv[1]])' "$engine")
    if [ "$engine" = goose ]; then
      case "$(uname -s)-$(uname -m)" in
        Linux-x86_64)
          target=x86_64-unknown-linux-gnu
          sha=8d193e48ebb5deb9fe8f1f151b49127d04c7cfa8d174beb9084ab0c7e7f0842e ;;
        Darwin-arm64)
          target=aarch64-apple-darwin
          sha=853313024acb9430620321b9df012bb4de7fd11d62614e1b95012a86fe5563ca ;;
        Darwin-x86_64)
          target=x86_64-apple-darwin
          sha=6219342e264140578505d8d7e4758ed310bb1a2dcd4fea8023e445ac242a05f5 ;;
        *) echo "Unsupported Goose runner" >&2; exit 1 ;;
      esac
      archive="$tools_dir/goose.tar.gz"
      curl -fsSL --retry 3 "https://github.com/block/goose/releases/download/v$version/goose-$target.tar.gz" -o "$archive"
      echo "$sha  $archive" | shasum -a 256 -c -
      tar xzf "$archive" -C "$tools_dir/bin"
    else
      package=opencode-ai
      if [ "$engine" = gemini ]; then package=@google/gemini-cli; fi
      npm install --prefix "$tools_dir" --include=optional --no-audit --no-fund "$package@$version"
      ln -sf "$tools_dir/node_modules/.bin/$engine" "$tools_dir/bin/$engine"
    fi
    test "$("$tools_dir/bin/$engine" --version | awk '{print $NF}')" = "$version"
    ;;
  *) echo "Unsupported agent" >&2; exit 1 ;;
esac
python3 -m venv "$tools_dir/venv"
"$tools_dir/venv/bin/python" -m pip install -q 'mcp==1.30.0' pillow
if [ "${1:-}" = web ]; then
  "$tools_dir/venv/bin/python" -m pip install -q -r scripts/web/prototype/requirements.txt
  "$tools_dir/venv/bin/python" -m playwright install --with-deps --only-shell chromium
fi
echo "$tools_dir/bin" >> "$GITHUB_PATH"
echo "$tools_dir/venv/bin" >> "$GITHUB_PATH"
