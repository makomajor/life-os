#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 fehlt. Installiere Python 3.10 oder neuer von python.org."
  read -r -p "Enter zum Schließen …" _
  exit 1
fi
python3 -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10 oder neuer erforderlich"'
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
if ! cmp -s requirements.txt .venv/installed-requirements.txt; then
  .venv/bin/python -m pip install -r requirements.txt
  cp requirements.txt .venv/installed-requirements.txt
fi
if [ ! -f data/auth.json ]; then .venv/bin/python -m backend.setup; fi
if curl -fsS http://127.0.0.1:8765/health >/dev/null 2>&1; then
  echo "Port 8765 ist bereits belegt. Prüfe, ob Life OS schon läuft."
  exit 1
fi
echo "Life OS startet auf http://127.0.0.1:8765"
echo "Zum Beenden: Ctrl+C. Daten liegen im Ordner data/."
if command -v open >/dev/null 2>&1; then
  (for _ in 1 2 3 4 5 6 7 8 9 10; do
    if curl -fsS http://127.0.0.1:8765/health >/dev/null 2>&1; then open http://127.0.0.1:8765; exit; fi
    sleep 1
  done) &
fi
exec .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8765 --no-proxy-headers
