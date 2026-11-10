#!/bin/zsh

set -e

ROOT="${0:A:h}"
cd "$ROOT"

python_path="$(command -v python3 || true)"
if [[ -z "$python_path" ]] || ! "$python_path" -c 'import sys; raise SystemExit(sys.version_info < (3, 10))'; then
  print "Life OS benötigt Python 3.10 oder neuer. Installation: python.org."
  read -r "answer?Zum Schließen Enter drücken. "
  exit 1
fi

exec "$python_path" -m app.launch
