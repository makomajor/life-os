"""Serve the organizer inside the existing Life OS authentication boundary."""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

WEB = Path(__file__).resolve().parents[1] / "web_organizer"
ASSETS = frozenset({"index.html", "style.css", "app.js", "sw.js", "manifest.json", "icon.svg", "welcome.html", "guide.html", "ARCANA.html", "ARCANA_v0.3.zip"})


def routes():
    router = APIRouter(prefix="/organizer")

    def serve(name):
        if name not in ASSETS or not (WEB / name).is_file():
            raise HTTPException(status_code=404, detail="Not found")
        # The standalone HTML is a download, not an inline script exception to CSP.
        if name == "ARCANA.html":
            return FileResponse(WEB / name, filename=name)
        return FileResponse(WEB / name)

    @router.get("")
    def organizer_redirect():
        return RedirectResponse("/organizer/", status_code=307)

    @router.get("/")
    def organizer_index():
        return serve("index.html")

    @router.get("/{asset:path}")
    def organizer_asset(asset: str):
        return serve(asset)

    return router
