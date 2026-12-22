"""Stage④ client: resource APIs only, with no SQL or database credentials."""
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

from contracts.browser import auxiliary_api, lease_unit
from tools.http_client import NoRedirect


class ResourceAPIError(RuntimeError):
    def __init__(self, status, payload):
        self.status, self.payload = status, payload
        super().__init__(payload.get('error', 'RESOURCE_API_ERROR'))


class ResourceClient:
    def __init__(self, connection):
        config = json.loads(Path(connection).read_text(encoding='utf-8'))
        base = urlsplit(config['base_url'])
        if (base.scheme != 'http' or base.hostname != '127.0.0.1' or not base.port
                or base.path or base.query or base.fragment or base.username or base.password
                or not isinstance(config['token'], str) or not config['token']):
            raise ValueError('需要本机资源服务连接配置')
        self.base, self.token = config['base_url'], config['token']
        self._plan_path = self._local_path(config.get('plan_url', self.base + '/plan'))
        self._endpoints = None

    def _local_path(self, address):
        url = urlsplit(address)
        base = urlsplit(self.base)
        if ((url.scheme, url.netloc) != (base.scheme, base.netloc)
                or not url.path.startswith('/') or url.path.startswith('//') or url.query or url.fragment):
            raise ValueError('资源接口须使用当前本机服务的地址')
        return url.path

    def _request(self, path, body=None, *, timeout=120):
        request = Request(self.base + path, data=json.dumps(body).encode() if body is not None else None,
            headers={'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json'})
        try:
            with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=timeout) as response:
                payload = json.loads(response.read((64 if path == self._plan_path else 8) * 1024 * 1024))
                if not isinstance(payload, dict):
                    raise ValueError('Invalid response')
                return payload
        except HTTPError as error:
            try:
                payload = json.loads(error.read(8192))
            except (ValueError, OSError):
                payload = {'error': 'INVALID_RESPONSE'}
            raise ResourceAPIError(error.code, payload if isinstance(payload, dict) else
                                   {'error': 'INVALID_RESPONSE'}) from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise ResourceAPIError(503, {'error': 'RESOURCE_RESPONSE_UNCONFIRMED'}) from None

    def plan(self):
        plan = self._request(self._plan_path)
        if plan.get('version') != 2:
            raise ValueError('需要 S′ v2，请同步升级资源服务和执行端')
        endpoints = {False: {}, True: {}}
        for scenario in plan['documents']:
            try:
                grouped, identity = lease_unit(scenario)
            except (KeyError, TypeError, ValueError):
                raise ResourceAPIError(400, {'error': 'INVALID_RESOURCE_ENDPOINT'}) from None
            api = scenario.get('auxiliary_api') or auxiliary_api(identity, False)
            if grouped:
                api = dict(api, heartbeat={'method': 'POST', 'url': f'/groups/{identity}/heartbeat'})
            endpoints[grouped][identity] = api
        self._endpoints = endpoints
        return plan

    def _action(self, identity, action, body, *, group=False, timeout=120):
        if self._endpoints is None:
            self.plan()
        endpoints = self._endpoints[group]
        if identity not in endpoints:
            raise ResourceAPIError(404, {'error': 'GROUP_NOT_FOUND' if group else 'DOCUMENT_NOT_FOUND'})
        try:
            endpoint = endpoints[identity][action]
            if endpoint['method'] != 'POST':
                raise ValueError('Invalid endpoint')
            path = self._local_path(self.base + endpoint['url'])
        except (KeyError, TypeError, ValueError):
            raise ResourceAPIError(400, {'error': 'INVALID_RESOURCE_ENDPOINT'}) from None
        return self._request(path, body, timeout=timeout)

    def setup(self, identity, request_id, *, group=False):
        return self._action(identity, 'setup', {'request_id': request_id}, group=group)

    def teardown(self, identity, lease_id, *, browser_stopped, group=False):
        return self._action(identity, 'teardown', {'lease_id': lease_id, 'browser_stopped': browser_stopped}, group=group)

    def heartbeat(self, identity, lease_id):
        return self._action(identity, 'heartbeat', {'lease_id': lease_id}, group=True, timeout=5)
