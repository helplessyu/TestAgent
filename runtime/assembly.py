"""组装执行器；main 只保留逐条用例调度。"""

from config import _settings

from tools.scenario_evaluator import ScenarioEvaluator


def build_pipeline(options, *, environment=None):
    from tools.direct_data import DirectDataAgent
    from tools.direct_environment import DirectEnvironment
    from workflow.runner import GraphOrchestrator
    from runtime.document_sandbox import DocumentSandbox
    environment = environment if environment is not None else DirectEnvironment(options.runtime, signing_key=_settings().get('DATA_CONTROL_SIGNING_KEY'))
    headed = getattr(options, "headed", False)
    from tools.opencode_sql import OpenCodeSQLGenerator
    generator = OpenCodeSQLGenerator(environment=environment)
    if getattr(options, "browser_backend", "agent-browser") == "testerarmy":
        from tools.testerarmy_browser import TesterArmyBrowser
        browser = TesterArmyBrowser(environment, headed=headed)
    else:
        from tools.opencode_browser import OpenCodeBrowser
        browser = OpenCodeBrowser(environment, headed=headed)
    def sandbox_factory(document, context):
        from exceptions import IntegrationNotConfigured
        resources = environment.resources
        if not isinstance(resources.signing_key, str):
            resources.signing_key = _settings().get('DATA_CONTROL_SIGNING_KEY')
        if not resources.signing_key:
            raise IntegrationNotConfigured('独立用例运行需要 DATA_CONTROL_SIGNING_KEY，以隔离 DIRTY 后的旧请求')
        if resources.batch_id is None:
            resources.verify_parallel_target(resources.signing_key)
        return DocumentSandbox(environment, context)

    return GraphOrchestrator(ScenarioEvaluator(), DirectDataAgent(environment, generator),
                             browser, debug=getattr(options, 'debug', True),  # DEBUG_TRACE
                             sandbox_factory=sandbox_factory,
                             renew_factory=lambda: build_pipeline(options, environment=environment.fresh()))
