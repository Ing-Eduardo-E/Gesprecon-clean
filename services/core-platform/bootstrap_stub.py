"""Stub HTTP server para A3 (F2.0).

Reemplazar por Django ASGI/WSGI real en F2.1 (paso B1+).
Expone:
    GET /healthz   -> {"service": "...", "status": "stub"}
    GET /readyz    -> {"service": "...", "status": "stub"}
    GET /*         -> 200 con eco de path
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

SERVICE = os.environ.get("SERVICE_NAME", "core-platform")
PORT = int(os.environ.get("PORT", "8000"))


class Handler(BaseHTTPRequestHandler):
    def _respond(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/healthz", "/readyz"):
            self._respond(200, {"service": SERVICE, "status": "stub", "endpoint": self.path})
        else:
            self._respond(200, {"service": SERVICE, "status": "stub", "path": self.path})

    def log_message(self, *args) -> None:  # silencia ruido en consola
        return


if __name__ == "__main__":
    print(f"[{SERVICE}] stub HTTP server listening on :{PORT}", flush=True)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
