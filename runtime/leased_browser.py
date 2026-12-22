"""Select the application's built-in stage-four browser, when explicitly configured."""
from tools.direct_environment import DirectEnvironment


def build_leased_browser(lease, item, directory, *, runtime=None, headed=False):
    environment = DirectEnvironment(runtime)
    platform = environment.platform
    if item.get('platform') != platform.name:
        raise ValueError('公共计划平台与当前 E2E_PLATFORM 不一致，拒绝派发浏览器')
    return platform.build_browser(lease, item, directory, runtime=runtime, headed=headed)
