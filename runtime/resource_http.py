"""Authenticated loopback APIs for stage④; the caller owns browser scheduling."""
import hmac
import json
import re
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from contracts.data_plan import unique_object
from runtime.resource_database import ResourceDatabase
from runtime.resource_service import ResourceService, ServiceError, load_plan
from runtime.state_store import write_json
from tools.direct_environment import DirectEnvironment


def resource_server(service, port, token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def respond(self, status, payload):
            data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.dispatch()

        def do_POST(self):
            self.dispatch()

        def dispatch(self):
            try:
                if (self.headers.get('Origin') or self.headers.get('Transfer-Encoding') or not hmac.compare_digest(
                        self.headers.get('Authorization', ''), 'Bearer ' + token)):
                    raise ServiceError(403, 'FORBIDDEN')
                if self.command == 'GET' and self.path == '/plan':
                    self.respond(200, service.public_plan())
                    return
                match = re.fullmatch(r'/(documents|groups)/([0-9a-f-]{36})/(setup|teardown|heartbeat)', self.path)
                if not match or self.command != 'POST':
                    raise ServiceError(404, 'NOT_FOUND')
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 4096:
                    raise ValueError('Request size')
                body = json.loads(self.rfile.read(length), object_pairs_hook=unique_object)
                scope, identity, action = match.groups()
                group = scope == 'groups'
                if action == 'heartbeat' and not group:
                    raise ServiceError(404, 'NOT_FOUND')
                fields = {'setup': {'request_id'}, 'heartbeat': {'lease_id'},
                          'teardown': {'lease_id', 'browser_stopped'}}
                if not isinstance(body, dict) or set(body) != fields[action]:
                    raise ValueError('Request schema')
                kwargs = {'group': True} if group else {}
                if action == 'setup':
                    result = service.setup(identity, body['request_id'], **kwargs)
                elif action == 'heartbeat':
                    result = service.heartbeat(identity, body['lease_id'])
                else:
                    result = service.teardown(identity, body['lease_id'], body['browser_stopped'], **kwargs)
                self.respond(200, result)
            except ServiceError as error:
                self.respond(error.status, error.payload)
            except (ValueError, TypeError, KeyError, UnicodeError):
                self.respond(400, {'error': 'INVALID_REQUEST'})
            except Exception:
                self.respond(503, {'error': 'SERVICE_UNCONFIRMED'})

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.daemon_threads = False
    return server


def serve(options):
    database, server, service = ResourceDatabase(DirectEnvironment(options.runtime)), None, None
    started = False
    token = None
    connection = options.state_dir / 'connection.json'
    try:
        documents = load_plan(options.source)
        database.validate(documents)
        service = ResourceService(documents, database, options.state_dir / 'leases')
        token = secrets.token_urlsafe(32)
        server = resource_server(service, options.port, token)
        database.start()
        started = True
        base = 'http://127.0.0.1:' + str(server.server_port)
        write_json({'batch_id': database.batch_id, 'plan_path': str(options.source), 'status': 'ACTIVE'},
                   options.state_dir / 'service.json')
        write_json({'base_url': base, 'token': token, 'plan_url': base + '/plan'}, connection)
        print('资源服务：' + base + '；私有连接信息：' + str(connection), flush=True)
        try:
            server.serve_forever(poll_interval=0.2)
        except KeyboardInterrupt:
            pass
        return int(bool(service.running))
    except Exception as error:
        print('资源服务未能正常运行：' + str(error), file=sys.stderr)
        return 1
    finally:
        if server is not None:
            server.server_close()
        if token is not None and connection.exists():
            saved = json.loads(connection.read_text(encoding='utf-8'))
            if saved.get('token') == token:
                connection.unlink()
        if database.reserved and service is not None:
            if service.running or not started:
                write_json({'batch_id': database.batch_id, 'status': 'DIRTY', 'running': service.running},
                           options.state_dir / 'service.json')
                print('仍有未清理租约，已保留应用锁和证据；未自动释放资源。', file=sys.stderr)
            else:
                database.close()
