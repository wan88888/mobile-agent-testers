#!/bin/bash
# Finder starts .command files outside the checkout.
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
exec python3 testhub.py "$@"
