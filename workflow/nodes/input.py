from runtime.debug_trace import debug_exception  # DEBUG_TRACE
from dataclasses import asdict
from pathlib import Path

from parsers.markdown_parser import read_scenario
from contracts.browser import ContractError, expectation_items
from workflow.state import issue


def read_input(state, services):
    source = dict(state['input'])
    try:
        document = read_scenario(Path(source['source_path']))
        source['source_hash'] = document.source_hash
        if services.expected_source_hash and document.source_hash != services.expected_source_hash:
            raise ValueError('SOURCE_CHANGED')
        index = source['case_index']
        if type(index) is not int or not 1 <= index <= len(document.cases):
            raise ValueError('CASE_INDEX_OUT_OF_RANGE')
        selected = document.cases[index - 1]
        source['case'] = asdict(selected)
        expectation_items(selected.expected)
        services.bind_input(selected, document.source_hash)
        if selected.blocked_reason:
            return {'input': source, 'issues': issue(state, 'READ', 'CASE_BLOCKED', selected.blocked_reason)}
        return {'input': source}
    except ContractError as error:
        debug_exception("input 节点捕获异常", error, source="workflow/nodes/input.py")  # DEBUG_TRACE
        return {'input': source, 'issues': issue(state, 'READ', 'AMBIGUOUS_EXPECTATIONS',
                                                '原文预期无法无歧义分项，未执行测试')}
    except Exception as error:
        debug_exception("input 节点捕获异常", error, source="workflow/nodes/input.py")  # DEBUG_TRACE
        return {'input': source, 'issues': issue(state, 'READ', 'INPUT_ERROR',
                                                '读取或解析用例失败（%s）' % type(error).__name__)}
