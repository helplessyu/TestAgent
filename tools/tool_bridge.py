"""Authenticated, serial loopback transport shared by native tool protocols."""
import hmac
import json
import secrets
import threading
from contextvars import copy_context
from http.server import BaseHTTPRequestHandler, HTTPServer


class LoopbackHTTPServer(HTTPServer):
    request_queue_size = 64


class LoopbackToolBridge:
    def __init__(self, callback):
        self.callback = callback
        self.token = secrets.token_urlsafe(32)
        self.stopping = threading.Event()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def setup(self):
                super().setup()
                self.connection.settimeout(3)

            def do_POST(self):
                if (self.path != owner.endpoint or self.headers.get('Origin')
                        or self.headers.get('Transfer-Encoding') or not hmac.compare_digest(
                            self.headers.get('Authorization', ''), 'Bearer ' + owner.token)):
                    self.send_error(403)
                    return
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 0 < length <= owner.max_body:
                        raise ValueError('Request size')
                    payload = owner.parse(json.loads(self.rfile.read(length)))
                except (ValueError, KeyError, TypeError, OSError):
                    self.send_error(400)
                    return
                if owner.stopping.is_set():
                    self.send_error(503)
                    return
                result = owner.invoke(payload)
                body = json.dumps(result, ensure_ascii=False).encode('utf-8')
                try:
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json; charset=utf-8')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass  # Caller may time out; registered writes still need cleanup.

        self.server = LoopbackHTTPServer(('127.0.0.1', 0), Handler)
        self.server.timeout = 0.1
        self.url = f'http://127.0.0.1:{self.server.server_port}{self.endpoint}'
        context = copy_context()
        self.thread = threading.Thread(target=lambda: context.run(self._serve), daemon=True)
        self.thread.start()

    def _serve(self):
        try:
            while not self.stopping.is_set():
                self.server.handle_request()
        finally:
            self.server.server_close()

    def close(self, timeout=5):
        self.stopping.set()
        self.thread.join(timeout)
        return not self.thread.is_alive()
