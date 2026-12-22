"""Generic origin validation plus optional application-specific route ownership."""
from urllib.parse import urlsplit
from adapters import get_platform
from tools.origin_proxy import origin


def validate_case_page(environment, context, url, base_url):
    if urlsplit(url).scheme not in {'http', 'https'} or origin(url) != origin(base_url):
        raise ValueError('验收页面必须来自当前测试应用')
    return get_platform(environment).validate_page_target(environment, context, url, base_url)
