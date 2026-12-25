#!/usr/bin/env bash
# Build the dispatch matrices before requesting any model credentials.
set -euo pipefail
smoke=0
if [ "$W" = smoke ]; then
  smoke=1
  A=none I=none W=amelie
fi
android=$(PERSONAS="$A" PLATFORM=android python3 scripts/matrix.py)
ios=$(PERSONAS="$I" PLATFORM=ios python3 scripts/matrix.py)
web=$(PERSONAS="$W" PLATFORM=web python3 scripts/matrix.py)
if [ "$web" != 'web=[]' ]; then
  case "$U" in
    https://*|http://*) ;;
    local:visual-probe)
      [ -n "${MAT_ENGINE:-}" ] || { echo "Local web_url requires an isolated CLI" >&2; exit 1; } ;;
    "") [ "$smoke" = 1 ] || { echo "web_personas needs web_url (https://...)" >&2; exit 1; } ;;
    *) echo "Expected an http or https web_url" >&2; exit 1 ;;
  esac
fi
if [ "$android" != 'android=[]' ] || [ "$ios" != 'ios=[]' ]; then
  [ "$HAS_PASSPHRASE" = true ] || { echo "Missing ARTIFACT_PASSPHRASE. Run setup first." >&2; exit 1; }
fi

# Match scripts/android/run_agent.sh. Even in a mixed run, never give a
# model credential to a robot-only or replay-only Android job.
android_agent=0
if [ "$android" != 'android=[]' ]; then
  if [ -n "$REPLAY_TRACES" ]; then
    repair_n=$(printf '%s' "$REPAIR" | tr -cd '0-9' | cut -c1)
    if [ "${repair_n:-0}" != 0 ]; then android_agent=1; fi
  elif [ "$MAP" != robot ] && [ "$MAP" != changes ]; then
    android_agent=1
  fi
fi
needs_model=$android_agent
if [ "$web" != 'web=[]' ] || [ "$ios" != 'ios=[]' ]; then needs_model=1; fi
printf '%s\n' "$android" "$ios" "$web" "smoke=$smoke" "android_agent=$android_agent" "needs_model=$needs_model"
