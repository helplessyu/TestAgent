"""集成尚未配置时的明确阻断异常。"""


class IntegrationNotConfigured(RuntimeError):
    pass


class IntegrationError(RuntimeError):
    """只包含受控错误码，不带服务响应正文或凭据。"""

    def __init__(self, service: str, code: str, *, cause=None):
        self.service = service
        self.code = code
        self.cause = cause
        message = "{} 调用失败：{}".format(service, code)
        if code == "MODEL_AUTH_FAILED":
            message += "（后端模型认证失败 HTTP 401，请更新 Chat2DB 中所选模型配置的 API Key）"
        if cause:
            message += "（%s）" % cause
        super().__init__(message)


class DataPlanRejected(IntegrationNotConfigured):
    """模型在规划预算内未能生成符合受控执行子集的方案。"""
    code = 'DATA_PLAN_POLICY_REJECTED'


class PlanningOutputError(IntegrationError):
    """A completed model answer has a repairable format error; reason is host-controlled."""

    def __init__(self, code, reason):
        self.reason = reason
        super().__init__('OpenCode', code)


class CleanupStoppedError(RuntimeError):
    """Cleanup work is confirmed stopped; residue remains."""

    def __init__(self, details):
        self.details = details
        super().__init__('CLEANUP_FAILED_AFTER_STOP')
