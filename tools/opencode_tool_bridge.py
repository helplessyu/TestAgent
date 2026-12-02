"""OpenCode tool request and response protocol."""
from tools.tool_bridge import LoopbackToolBridge


class OpenCodeToolBridge(LoopbackToolBridge):
    endpoint = '/tool'
    max_body = 30000

    @staticmethod
    def parse(payload):
        if (not isinstance(payload, dict) or set(payload) != {'tool', 'args'}
                or not isinstance(payload['tool'], str) or not isinstance(payload['args'], dict)):
            raise ValueError('Request schema')
        return payload

    def invoke(self, payload):
        try:
            return {'ok': True, 'data': self.callback(payload['tool'], payload['args'])}
        except (ValueError, RuntimeError) as error:
            return {'ok': False, 'error': str(error)[:1200]}
        except Exception:
            return {'ok': False, 'error': '工具执行失败；查看本轮框架记录，不重试写入'}
