"""Implemento LogixPay-API: salud, login y liquidaciones protegidas.

Uso datos ficticios y leo la credencial desde un archivo externo a la imagen.
"""
import base64
import hashlib
import hmac
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


def encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


class Application:
    def __init__(self, secret_path, node="local"):
        secret = json.loads(Path(secret_path).read_text(encoding="utf-8"))
        self.username = secret["username"]
        self.password = secret["password"]
        if not self.username or len(self.password) < 24:
            raise ValueError("Se requiere usuario y contraseña generada de al menos 24 caracteres")
        self.key = hmac.digest(self.password.encode(), b"finlogix-session-v1", "sha256")
        self.node = node

    def token(self, now=None):
        now = int(time.time()) if now is None else now
        payload = encode(json.dumps({"sub": self.username, "exp": now + 900}, separators=(",", ":")).encode())
        return payload + "." + encode(hmac.digest(self.key, payload.encode(), "sha256"))

    def authorized(self, header):
        if not header.startswith("Bearer "):
            return False
        try:
            payload, signature = header[7:].split(".")
            if not hmac.compare_digest(signature, encode(hmac.digest(self.key, payload.encode(), "sha256"))):
                return False
            claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
            return claims.get("sub") == self.username and int(claims["exp"]) > time.time()
        except (ValueError, KeyError, TypeError, UnicodeError):
            return False


def handler_for(app):
    class Handler(BaseHTTPRequestHandler):
        server_version = "LogixPay"
        sys_version = ""

        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def reply(self, code, body):
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/health":
                self.reply(200, {"status": "ok", "service": "LogixPay-API", "node": app.node})
            elif path == "/api/v1/liquidaciones":
                if not app.authorized(self.headers.get("Authorization", "")):
                    self.reply(401, {"error": "Se requiere autenticación"})
                    return
                self.reply(200, {"demo": True, "node": app.node, "liquidaciones": [
                    {"id": "DEMO-001", "monto_clp": 125000, "estado": "pendiente"},
                    {"id": "DEMO-002", "monto_clp": 89000, "estado": "autorizada"}
                ]})
            else:
                self.reply(404, {"error": "Ruta inexistente"})

        def do_POST(self):
            if urlsplit(self.path).path != "/api/v1/auth/login":
                self.reply(404, {"error": "Ruta inexistente"})
                return
            if self.headers.get("Transfer-Encoding"):
                self.reply(400, {"error": "Codificación no admitida"})
                return
            if self.headers.get_content_type() != "application/json":
                self.reply(415, {"error": "Usa application/json"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if size < 1 or size > 4096:
                    self.reply(413, {"error": "Tamaño de solicitud inválido"})
                    return
                body = json.loads(self.rfile.read(size))
                username, password = body.get("username"), body.get("password")
                if not isinstance(username, str) or not isinstance(password, str):
                    raise ValueError()
            except (ValueError, TypeError, AttributeError, UnicodeError):
                self.reply(400, {"error": "JSON inválido"})
                return
            valid_user = hmac.compare_digest(username.encode(), app.username.encode())
            valid_password = hmac.compare_digest(password.encode(), app.password.encode())
            if not (valid_user and valid_password):
                self.reply(401, {"error": "Credenciales inválidas"})
                return
            self.reply(200, {"access_token": app.token(), "token_type": "Bearer", "expires_in": 900})

        def log_message(self, fmt, *args):
            # Registro método, ruta y código; no registro cuerpos, cabeceras ni contraseñas.
            print(json.dumps({"node": app.node, "method": self.command,
                              "path": urlsplit(self.path).path, "status": str(args[1]) if len(args) > 1 else ""}), flush=True)

    return Handler


if __name__ == "__main__":
    config = Application(os.environ.get("APP_SECRET_FILE", "/run/secrets/app.json"), os.environ.get("NODE_LABEL", "local"))
    ThreadingHTTPServer(("0.0.0.0", 8000), handler_for(config)).serve_forever()
