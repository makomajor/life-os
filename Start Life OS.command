#!/bin/zsh
set -e
ROOT="${0:A:h}"
cd "$ROOT"
if [[ ! -x "$ROOT/.venv-server/bin/python" ]] || ! "$ROOT/.venv-server/bin/python" -c 'import fastapi, uvicorn' 2>/dev/null; then
  print "Bitte zuerst Setup Life OS Workspace.command ausführen."
  print "Сначала запустите Setup Life OS Workspace.command."
  read -r "answer?Enter zum Schließen / Enter для закрытия. "
  exit 1
fi
exec "$ROOT/.venv-server/bin/python" -m app.server_launch "$@"
