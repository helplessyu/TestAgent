"""仅转发当前隔离 HTTP origin；在浏览器发往其他本机端口前拒绝请求。"""
import http.client
import select
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


def origin(url):
    value = urlsplit(url)
    scheme = {'ws': 'http', 'wss': 'https'}.get(value.scheme, value.scheme)
    return scheme, value.hostname, value.port or (443 if scheme == 'https' else 80)


class OriginProxy:
    def __init__(self, allowed_url):
        self.allowed = origin(allowed_url)
        if self.allowed[0] != 'http':
            raise ValueError('当前隔离代理仅支持已声明的本机 HTTP 应用')
        self.stopping = threading.Event()
        self.condition = threading.Condition()
        self.active = 0
        owner = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'

            def setup(self):
                super().setup()
                with owner.condition:
                    owner.active += 1

            def finish(self):
                try:
                    super().finish()
                finally:
                    with owner.condition:
                        owner.active -= 1
                        owner.condition.notify_all()

            def log_message(self, *args):
                pass

            def do_CONNECT(self):
                # Chrome 的本机 ws:// 连接也可能先使用 CONNECT；仅放行已声明的主机和端口。
                try:
                    target = urlsplit('http://' + self.path)
                    allowed = (target.hostname == owner.allowed[1] and target.port == owner.allowed[2]
                               and not target.username and not target.password
                               and not target.path and not target.query and not target.fragment)
                except ValueError:
                    allowed = False
                if not allowed:
                    self.send_error(403, 'Origin is not allowed')
                    return
                upstream = None
                try:
                    upstream = socket.create_connection((owner.allowed[1], owner.allowed[2]), timeout=30)
                    self.connection.settimeout(30)
                    self.send_response_only(200, 'Connection established')
                    self.end_headers()
                    self.wfile.flush()
                    # 也保留与 CONNECT 合并到达、已被请求解析器预读的客户端字节。
                    timeout = self.connection.gettimeout()
                    self.connection.setblocking(False)
                    try:
                        buffered = self.rfile.read1(65536)
                        if buffered:
                            upstream.sendall(buffered)
                    except (BlockingIOError, TimeoutError):
                        pass
                    finally:
                        self.connection.settimeout(timeout)
                    while not owner.stopping.is_set():
                        readable, _, _ = select.select([self.connection, upstream], [], [], 0.25)
                        for source in readable:
                            data = source.recv(65536)
                            if not data:
                                return
                            (upstream if source is self.connection else self.connection).sendall(data)
                except OSError:
                    pass
                finally:
                    self.close_connection = True
                    if upstream is not None:
                        upstream.close()

            def forward(self):
                target = urlsplit(self.path)
                if (origin(self.path) != owner.allowed or target.username or target.password
                        or self.headers.get('Transfer-Encoding')):
                    self.send_error(403, 'Origin or transfer mode is not allowed')
                    return
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 0 <= length <= 16 * 1024 * 1024:
                        self.send_error(413)
                        return
                except ValueError:
                    self.send_error(400)
                    return
                self.connection.settimeout(30)
                body = self.rfile.read(length) if length else None
                upstream = http.client.HTTPConnection(owner.allowed[1], owner.allowed[2], timeout=30)
                upgrade = self.headers.get('Upgrade', '').lower() == 'websocket'
                excluded = {'proxy-connection', 'proxy-authorization', 'transfer-encoding', 'connection'}
                headers = {key: value for key, value in self.headers.items() if key.lower() not in excluded}
                headers['Host'] = target.netloc
                headers['Connection'] = 'Upgrade' if upgrade else 'close'
                try:
                    path = target.path or '/'
                    if target.query:
                        path += '?' + target.query
                    upstream.request(self.command, path, body=body, headers=headers)
                    response = upstream.getresponse()
                    self.send_response_only(response.status, response.reason)
                    for key, value in response.getheaders():
                        if key.lower() not in {'transfer-encoding', 'connection'}:
                            self.send_header(key, value)
                    self.send_header('Connection', 'Upgrade' if response.status == 101 else 'close')
                    self.end_headers()
                    self.wfile.flush()
                    if response.status == 101:
                        sock = upstream.sock or response.fp.raw._sock
                        # HTTPResponse 可能已把握手后的首帧预读进缓冲区；直接 recv 会丢失该帧。
                        timeout = sock.gettimeout()
                        sock.setblocking(False)
                        try:
                            buffered = response.fp.read1(65536)
                            if buffered:
                                self.connection.sendall(buffered)
                        except (BlockingIOError, TimeoutError):
                            pass
                        finally:
                            sock.settimeout(timeout)
                        while not owner.stopping.is_set():
                            readable, _, _ = select.select([self.connection, sock], [], [], 0.25)
                            for source in readable:
                                data = source.recv(65536)
                                if not data:
                                    return
                                (sock if source is self.connection else self.connection).sendall(data)
                    else:
                        while not owner.stopping.is_set():
                            chunk = response.read1(65536)
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            self.wfile.flush()
                except (OSError, http.client.HTTPException):
                    # 响应可能已经开始；关闭连接让浏览器记录真实失败，不伪造成功。
                    pass
                finally:
                    self.close_connection = True
                    upstream.close()

            do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = forward

        class Server(ThreadingHTTPServer):
            def handle_error(self, request, client_address):
                if not isinstance(sys.exc_info()[1], OSError):
                    super().handle_error(request, client_address)

        self.server = Server(('127.0.0.1', 0), Handler)
        self.server.daemon_threads = True
        self.server.block_on_close = False
        self.url = 'http://127.0.0.1:%d' % self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.stopping.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        with self.condition:
            if not self.condition.wait_for(lambda: self.active == 0, timeout=35):
                raise RuntimeError('隔离代理仍有未完成请求，不能开始数据库恢复')
