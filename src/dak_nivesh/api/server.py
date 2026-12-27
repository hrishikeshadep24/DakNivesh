"""
Dak Nivesh Customer API HTTP Server.
Provides a lightweight HTTP server implementation using Python standard library `http.server`.
Wraps `DakNiveshAPI` with zero third-party web framework dependencies.
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import logging
from typing import Optional
from pathlib import Path
import sys

from src.dak_nivesh.api.api_router import DakNiveshAPI

logger = logging.getLogger("dak_nivesh.api.server")


def create_handler_class(api: DakNiveshAPI):
    """Factory creating a BaseHTTPRequestHandler bound to a DakNiveshAPI instance."""

    class DakNiveshHTTPRequestHandler(BaseHTTPRequestHandler):
        def do_OPTIONS(self):
            status, headers, body = api.handle_request("OPTIONS", self.path)
            self._send_response(status, headers, body)

        def do_GET(self):
            status, headers, body = api.handle_request("GET", self.path)
            self._send_response(status, headers, body)

        def do_POST(self):
            content_length = int(self.headers.get("Content-Length", 0))
            body_bytes = self.rfile.read(content_length) if content_length > 0 else b""
            status, headers, body = api.handle_request("POST", self.path, body_bytes=body_bytes)
            self._send_response(status, headers, body)

        def _send_response(self, status: int, headers: dict, body: str):
            self.send_response(status)
            for k, v in headers.items():
                self.send_header(k, v)
            body_encoded = body.encode("utf-8")
            self.send_header("Content-Length", str(len(body_encoded)))
            self.end_headers()
            if body_encoded:
                self.wfile.write(body_encoded)

        def log_message(self, format, *args):
            logger.info("%s - %s", self.address_string(), format % args)

    return DakNiveshHTTPRequestHandler


class DakNiveshServer:
    """Standard-library HTTP server running the Dak Nivesh API."""

    def __init__(self, api: DakNiveshAPI, host: str = "127.0.0.1", port: int = 8000):
        self.api = api
        self.host = host
        self.port = port
        handler_cls = create_handler_class(api)
        self.server = HTTPServer((host, port), handler_cls)

    def serve_forever(self):
        logger.info("Starting Dak Nivesh API Server on http://%s:%d", self.host, self.port)
        print(f"Dak Nivesh Customer API Server running at http://{self.host}:{self.port}")
        print("Press Ctrl+C to stop.")
        try:
            self.server.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down API server...")
        finally:
            self.server.server_close()
