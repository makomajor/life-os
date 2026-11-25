"""Open an existing local instance or start Life OS and its browser."""

from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from http.server import ThreadingHTTPServer
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

from app import lifeos


def running_instance(url: str) -> dict | None:
    try:
        opener = build_opener(ProxyHandler({}))
        with opener.open(f"{url}/api/health", timeout=2) as response:
            payload = json.load(response)
        return payload if isinstance(payload, dict) else None
    except (OSError, URLError, ValueError):
        return None


def _main() -> None:
    parser = argparse.ArgumentParser(description="Life OS lokal starten")
    parser.add_argument("--port", type=int, default=lifeos.PORT, help="Lokaler Port (Standard: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Browser nicht automatisch öffnen")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Der Port muss zwischen 1 und 65535 liegen.")
    lifeos.PORT = args.port
    alternate_port = args.port + 1 if args.port < 65535 else 8765
    url = f"http://127.0.0.1:{args.port}"
    existing = running_instance(url)
    if existing and existing.get("app") == "life-os":
        if existing.get("instance") != lifeos.health_payload()["instance"]:
            raise SystemExit(f"Auf diesem Port läuft Life OS mit einer anderen Datenbank. Verwenden Sie --port {alternate_port}.")
        print(f"Life OS läuft bereits: {url}", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        return

    from app.ownership import DatabaseLease
    with DatabaseLease(lifeos.DB_PATH):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", args.port), lifeos.LifeOSHandler)
        except OSError as exc:
            raise SystemExit(f"Port {args.port} ist belegt oder nicht verfügbar. Verwenden Sie --port {alternate_port}.") from exc
        try:
            lifeos.init_db()
            print(f"Life OS: {url}\nDatenbank: {lifeos.DB_PATH}\nBeenden: Ctrl+C", flush=True)
            if not args.no_browser:
                timer = threading.Timer(0.3, webbrowser.open, args=(url,))
                timer.daemon = True
                timer.start()
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nLife OS wurde beendet.", flush=True)
        finally:
            server.server_close()


def main() -> None:
    _main()


if __name__ == "__main__":
    main()
