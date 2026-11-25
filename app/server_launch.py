"""Run the authenticated workspace on loopback; never expose this HTTP mode."""
import argparse
import os
import threading
import webbrowser
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Life OS Workspace")
    parser.add_argument("--port", type=int, default=8870)
    parser.add_argument("--database", type=Path, default=Path(os.environ.get("LIFEOS_DB_PATH", Path(__file__).resolve().parents[1] / "data/life.sqlite3")))
    parser.add_argument("--backups", type=Path, default=os.environ.get("LIFEOS_BACKUP_DIR"))
    parser.add_argument("--auth-file", type=Path, default=os.environ.get("LIFEOS_AUTH_PATH"))
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Ungültiger Port")
    import uvicorn
    from app.server import create_app
    from app.launch import running_instance
    url = f"http://127.0.0.1:{args.port}"
    app = create_app(args.database, backups=args.backups, auth_path=args.auth_file)
    existing = running_instance(url)
    if existing:
        if existing.get("server") == "workspace-v1" and existing.get("instance") == app.state.storage.core.health_payload()["instance"]:
            print(f"Life OS läuft bereits: {url}", flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            return
        raise SystemExit("Dieser Port ist bereits belegt. Bitte --port verwenden.")
    legacy = running_instance("http://127.0.0.1:8765")
    if legacy and legacy.get("instance") == app.state.storage.core.health_payload()["instance"]:
        raise SystemExit("Bitte zuerst den alten Life-OS-Server auf Port 8765 beenden. / Сначала остановите старый сервер на порту 8765.")
    print(f"Life OS Workspace: {url}\nDatenbank: {args.database.resolve()}", flush=True)
    if not args.no_browser:
        timer = threading.Timer(1, webbrowser.open, args=(url,))
        timer.daemon = True
        timer.start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1,
                proxy_headers=False, access_log=False)


if __name__ == "__main__":
    main()
