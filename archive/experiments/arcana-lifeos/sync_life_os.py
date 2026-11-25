"""Copy the organizer's public assets into an existing Life OS checkout."""
import argparse
import hashlib
import json
from pathlib import Path

FILES = ("index.html", "style.css", "app.js", "sw.js", "manifest.json", "icon.svg", "welcome.html", "guide.html", "ARCANA.html")


def sync(destination):
    project = Path(__file__).resolve().parent
    source = project / "code"
    if not (destination / "app" / "server.py").is_file():
        raise SystemExit("Expected the existing Life OS repository")
    payload = {name: (source / name).read_bytes() for name in FILES}
    payload["ARCANA_v0.3.zip"] = (project / "ARCANA_v0.3.zip").read_bytes()
    html = payload["index.html"].decode()
    assert html.count("<body>") == 1 and html.count("<aside>") == 1
    html = html.replace("<body>", '<body data-lifeos-hosted="true">', 1)
    html = html.replace("<aside>", '<aside><a class="lifeos-back" href="/?view=projects">Life OS</a>', 1)
    payload["index.html"] = html.encode()
    target = destination / "web_organizer"
    target.mkdir(exist_ok=True)
    hashes = {}
    for name, data in payload.items():
        path = target / name
        if not path.exists() or path.read_bytes() != data:
            temporary = path.with_name(path.name + ".tmp")
            temporary.write_bytes(data)
            temporary.replace(path)
        assert path.read_bytes() == data
        hashes[name] = hashlib.sha256(data).hexdigest()
    (target / "asset-manifest.json").write_text(json.dumps({"source": "Projects/Organizer/code", "mode": "lifeos-authenticated", "sha256": hashes}, indent=2) + "\n")
    print(f"Synchronized and verified {len(payload)} organizer assets into {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--life-os", type=Path, required=True)
    sync(parser.parse_args().life_os.resolve())
