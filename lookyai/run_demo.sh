#!/bin/sh
# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
# One machine, no VM: start DeezAI, let the pretend agent probe it, then check. About 40 seconds.
#   sh lookyai/run_demo.sh            polite agent
#   sh lookyai/run_demo.sh --sneaky   agent that ignores the notice
set -e
cd "$(dirname "$0")/.."
DATA=$(mktemp -d)
python3 deezai.py --watch 30 --logdir "$DATA" --reportdir "$DATA/reports" > "$DATA/watcher.txt" 2>&1 &
sleep 6
python3 lookyai/fake_agent.py --target 127.0.0.1 "$@"
wait
grep "Needs a look\|Worth knowing" "$DATA/watcher.txt" | head -12
echo
python3 lookyai/verify.py --logdir "$DATA" "$@"
echo "Demo data kept in $DATA (make a spreadsheet: python3 deezai.py --spreadsheet --logdir $DATA)"
