#!/usr/bin/env sh
# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
# Start DeezAI's dashboard, home-aware (Linux / macOS).
#
#   tools/start-deezai.sh                 # auto: full features on your home router, away rules anywhere else
#   tools/start-deezai.sh remember-home   # run once at home: remember this router as home
#   tools/start-deezai.sh tablet          # at home: also open it from your phone/tablet (key link)
#   tools/start-deezai.sh away            # force away rules (university, cafe, work)
#   tools/start-deezai.sh home            # force home rules
set -e
cd "$(dirname "$0")/.."
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
case "${1:-auto}" in
  remember-home) exec "$PY" deezai.py --remember-home ;;
  forget-homes)  exec "$PY" deezai.py --forget-homes ;;
  tablet)        set -- --place auto --ui-host 0.0.0.0 ;;
  auto|home|away) set -- --place "${1:-auto}" ;;
  *) echo "Use: $0 [auto|home|away|tablet|remember-home|forget-homes]"; exit 2 ;;
esac
echo "Starting DeezAI. Open http://127.0.0.1:8765/ - Ctrl+C stops it."
exec "$PY" deezai.py --ui "$@"
