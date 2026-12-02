"""Normal application HTTP requests; authentication stays with the caller."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request

from exceptions import IntegrationError
from tools.http_client import HttpClient


class ApplicationAPI(HttpClient):
    def request(self, method, path, payload=None):
        body = None if payload is None else json.dumps(payload).encode('utf-8')
        headers = {'Accept': 'application/json', 'Content-Type': 'application/json',
                   'User-Agent': 'python-e2e-application', **self.headers}
        request = Request(self.base_url + path, data=body, headers=headers, method=method)
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                raw = response.read(self.MAX_RESPONSE + 1)
            if len(raw) > self.MAX_RESPONSE:
                raise IntegrationError(self.service, 'RESPONSE_TOO_LARGE')
            return json.loads(raw)
        except HTTPError as error:
            code = error.code
            error.close()
            raise IntegrationError(self.service, 'HTTP_' + str(code)) from None
        except (URLError, OSError, TimeoutError) as error:
            cause = getattr(error, 'reason', error)
            raise IntegrationError(self.service, 'NETWORK_ERROR', cause=type(cause).__name__) from None
        except (ValueError, UnicodeError):
            raise IntegrationError(self.service, 'INVALID_JSON') from None
