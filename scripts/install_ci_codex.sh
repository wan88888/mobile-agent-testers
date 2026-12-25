#!/usr/bin/env bash
# Compatibility entry point for workflows that pinned the original installer.
set -euo pipefail
export MAT_ENGINE=codex
exec bash "$(dirname "$0")/install_ci_agent.sh" "$@"
