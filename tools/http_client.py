"""标准库 HTTP 客户端：禁用重定向，限制响应大小，统一错误码。"""

import json
import socket
import threading
import time
from contextlib import contextmanager
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from exceptions import IntegrationError


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class HttpClient:
    MAX_RESPONSE = 8 * 1024 * 1024

    def __init__(self, service, base_url, headers=None, timeout=120):
        url = urlsplit(base_url)
        local = url.hostname in {"127.0.0.1", "localhost", "::1"}
        if (url.scheme not in {"http", "https"} or not url.hostname
                or url.username or url.password or url.query or url.fragment
                or (url.scheme == "http" and not local)):
            raise ValueError("接口地址必须为 HTTPS 或本机 HTTP，且不得包含凭据")
        if timeout <= 0:
            raise ValueError("接口超时必须大于零")
        self.service = service
        self.base_url = base_url.rstrip("/")
        self.headers = headers or {}
        self.timeout = timeout
        self.opener = build_opener(NoRedirect())

    def _open(self, path, payload=None, accept="application/json"):
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Accept": accept, **self.headers}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(self.base_url + path, data=data, headers=headers)
        try:
            return self.opener.open(request, timeout=self.timeout)
        except HTTPError as error:
            code = error.code
            error.close()
            raise IntegrationError(self.service, "HTTP_{}".format(code)) from None
        except (URLError, OSError, TimeoutError) as error:
            cause = getattr(error, 'reason', error)
            raise IntegrationError(self.service, "NETWORK_ERROR", cause=type(cause).__name__) from None

    def json(self, path, payload=None):
        try:
            with self._bounded_open(path, payload) as response:
                raw = response.read(self.MAX_RESPONSE + 1)
            if len(raw) > self.MAX_RESPONSE:
                raise IntegrationError(self.service, "RESPONSE_TOO_LARGE")
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeError):
            raise IntegrationError(self.service, "INVALID_JSON") from None
        except (OSError, TimeoutError, IncompleteRead) as error:
            raise IntegrationError(self.service, "NETWORK_ERROR", cause=type(error).__name__) from None

    @contextmanager
    def _bounded_open(self, path, payload=None, accept='application/json'):
        """同时限制总读取时长，防止 SSE 持续滴流绕过 socket 空闲超时。"""
        started = time.monotonic()
        with self._open(path, payload, accept) as response:
            expired = threading.Event()
            raw_socket = getattr(getattr(getattr(response, 'fp', None), 'raw', None), '_sock', None)

            def abort():
                expired.set()
                if raw_socket is not None:
                    try:
                        raw_socket.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

            timer = threading.Timer(max(0.001, self.timeout - (time.monotonic() - started)), abort)
            timer.daemon = True
            timer.start()
            try:
                yield response
                if expired.is_set():
                    raise TimeoutError('HTTP 总时间预算耗尽')
            finally:
                timer.cancel()
