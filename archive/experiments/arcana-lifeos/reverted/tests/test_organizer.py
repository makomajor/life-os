import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from app.server import create_app


class OrganizerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.temp.name) / "synthetic.sqlite3")
        self.context = TestClient(self.app, base_url="http://127.0.0.1:8870")
        self.client = self.context.__enter__()
        csrf = self.client.get("/auth/status").json()["csrf"]
        response = self.client.post("/auth/setup", json={"password": "synthetic-organizer-123"}, headers={"X-LifeOS-CSRF": csrf})
        self.assertEqual(response.status_code, 200)

    def tearDown(self):
        self.context.__exit__(None, None, None)
        self.temp.cleanup()

    def test_organizer_requires_existing_login(self):
        guest = TestClient(self.app, base_url="http://127.0.0.1:8870")
        for path in ("/organizer", "/organizer/", "/organizer/app.js", "/organizer/ARCANA_v0.3.zip"):
            self.assertEqual(guest.get(path).status_code, 401, path)
        self.assertEqual(self.client.get("/organizer", follow_redirects=False).headers["location"], "/organizer/")

    def test_hosted_assets_preserve_csp_and_navigation(self):
        response = self.client.get("/organizer/")
        self.assertEqual(response.status_code, 200)
        self.assertIn('data-lifeos-hosted="true"', response.text)
        self.assertIn('href="/?view=projects"', response.text)
        self.assertNotIn("onclick=", response.text)
        self.assertIn("script-src 'self';", response.headers["content-security-policy"])
        self.assertEqual(response.headers["cache-control"], "no-store")
        for name in ("style.css", "app.js", "manifest.json", "icon.svg", "welcome.html", "guide.html"):
            self.assertEqual(self.client.get("/organizer/" + name).status_code, 200, name)
        self.assertIn("lifeosHosted", self.client.get("/organizer/app.js").text)
        self.assertIn("attachment", self.client.get("/organizer/ARCANA.html").headers["content-disposition"])
        self.assertTrue(self.client.get("/organizer/ARCANA_v0.3.zip").content.startswith(b"PK"))
        self.assertIn("projects", self.client.get("/api/v1/state").json())

    def test_unknown_paths_never_serve_repository_files(self):
        for path in ("/organizer/asset-manifest.json", "/organizer/server.py", "/organizer/anything/nested.js", "/organizer/%2e%2e%2fapp%2fserver.py"):
            self.assertEqual(self.client.get(path).status_code, 404, path)


if __name__ == "__main__":
    unittest.main()
