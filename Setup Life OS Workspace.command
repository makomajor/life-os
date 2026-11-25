#!/bin/zsh
set -e
ROOT="${0:A:h}"
cd "$ROOT"
python3 -c 'import sys; raise SystemExit(sys.version_info < (3, 12))' || {
  print "Python 3.12 oder neuer erforderlich / Нужен Python 3.12 или новее."
  exit 1
}
python3 -m venv .venv-server
.venv-server/bin/python -m pip install -r requirements-server-lock.txt
print "Fertig. Start Life OS.command öffnen / Готово. Откройте Start Life OS.command."
read -r "answer?Enter zum Schließen / Enter для закрытия. "
