"""标准库 HTTP 客户端：禁用重定向，限制响应大小，统一错误码。"""

import json
import socket
import sys
import threading
import time
from contextlib import contextmanager
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from exceptions import IntegrationError
from runtime.metrics import start_model_request, observe_usage, finish_model_request
from runtime.debug_trace import debug_exception, model_request, model_response  # DEBUG_TRACE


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
        # DEBUG_TRACE_BEGIN: 只记录模型正文；其他接口不复制连接配置、认证信息或响应正文。
        started = time.monotonic()
        metric_call = start_model_request(self.service, (payload or {}).get('model')) if path.endswith('/chat/completions') else None
        request_id = model_request(self.service, path, payload) if path.endswith('/chat/completions') else None
        try:
            with self._bounded_open(path, payload) as response:
                raw = response.read(self.MAX_RESPONSE + 1)
            if len(raw) > self.MAX_RESPONSE:
                raise IntegrationError(self.service, "RESPONSE_TOO_LARGE")
            value = json.loads(raw.decode("utf-8"))
            observe_usage(metric_call, value.get('usage') if isinstance(value, dict) else None)
            if request_id:
                choices = value.get('choices', []) if isinstance(value, dict) else []
                first = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
                message = first.get('message')
                content = message.get('content') if isinstance(message, dict) else None
                model_response(self.service, request_id, content, usage=value.get('usage') if isinstance(value, dict) else None,
                               duration_ms=round((time.monotonic() - started) * 1000),
                               completed=first.get('finish_reason') == 'stop', completion_reason=first.get('finish_reason'))
            return value
        except (ValueError, UnicodeError):
            raise IntegrationError(self.service, "INVALID_JSON") from None
        except (OSError, TimeoutError, IncompleteRead) as error:
            raise IntegrationError(self.service, "NETWORK_ERROR", cause=type(error).__name__) from None
        except IntegrationError as error:
            debug_exception('模型或 HTTP 请求失败', error, source='tools/http_client.py · HttpClient.json',
                            data={'request_id': request_id, 'endpoint': path})
            raise
        finally:
            finish_model_request(metric_call, failed=sys.exc_info()[0] is not None)
        # DEBUG_TRACE_END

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
