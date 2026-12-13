import importlib.util
import json
import secrets
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

spec = importlib.util.spec_from_file_location("finlogix_app", Path(__file__).parents[1] / "backend" / "app.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SecurityAndContinuity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.password = secrets.token_urlsafe(32)
        cls.path = Path(cls.tmp.name) / "secret.json"
        cls.path.write_text(json.dumps({"username": "test-user", "password": cls.password}))
        cls.app = module.Application(cls.path, "node-a")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), module.handler_for(cls.app))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def call(self, path, body=None, token=""):
        headers = {"Authorization": "Bearer " + token} if token else {}
        if body is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=None if body is None else json.dumps(body).encode(), headers=headers)
        try:
            with urllib.request.urlopen(req) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as response:
            return response.code, json.load(response)

    def test_health_public(self):
        self.assertEqual(self.call("/health")[0], 200)

    def test_liquidaciones_requires_auth(self):
        self.assertEqual(self.call("/api/v1/liquidaciones")[0], 401)

    def test_login_and_query(self):
        code, body = self.call("/api/v1/auth/login", {"username": "test-user", "password": self.password})
        self.assertEqual(code, 200)
        code, rows = self.call("/api/v1/liquidaciones", token=body["access_token"])
        self.assertEqual(code, 200)
        self.assertTrue(rows["demo"])

    def test_invalid_password_rejected(self):
        self.assertEqual(self.call("/api/v1/auth/login", {"username": "test-user", "password": secrets.token_urlsafe(16)})[0], 401)

    def test_malformed_login_rejected(self):
        self.assertEqual(self.call("/api/v1/auth/login", ["bad"])[0], 400)

    def test_tampered_token_rejected(self):
        token = self.app.token()
        token = ("A" if token[0] != "A" else "B") + token[1:]
        self.assertFalse(self.app.authorized("Bearer " + token))

    def test_expired_token_rejected(self):
        self.assertFalse(self.app.authorized("Bearer " + self.app.token(now=0)))

    def test_token_valid_across_nodes(self):
        other = module.Application(self.path, "node-b")
        self.assertTrue(other.authorized("Bearer " + self.app.token()))


if __name__ == "__main__":
    unittest.main()
