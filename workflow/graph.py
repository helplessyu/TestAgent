"""Fixed Graph v1; branches are code, specialist work is delegated to tools."""
from functools import partial

from langgraph.graph import END, START, StateGraph

from workflow.nodes.assessment import assess, check_capability
from workflow.nodes.cleanup import cleanup
from workflow.data_lifecycle import prepare_data
from workflow.nodes.input import read_input
from workflow.nodes.report import summarize
from workflow.nodes.test import execute_test
from workflow.state import E2EState
from runtime.metrics import tracked_node
from runtime.debug_trace import traced_node, traced_route  # DEBUG_TRACE


def build_graph(services):
    builder = StateGraph(E2EState)
    for name, function in [('read_input', read_input), ('assess', assess),
                           ('check_capability', check_capability), ('prepare_data', prepare_data),
                           ('execute_test', execute_test), ('cleanup', cleanup), ('report', summarize)]:
        fixed_next = {'execute_test': 'cleanup', 'cleanup': 'report', 'report': 'END'}
        builder.add_node(name, tracked_node(name, traced_node(name, partial(function, services=services), services, fixed_next.get(name))))  # DEBUG_TRACE
    builder.add_edge(START, 'read_input')
    builder.add_conditional_edges('read_input', traced_route('read_input', lambda state: 'cleanup' if state['issues'] else 'assess', services.trace),  # DEBUG_TRACE
                                 ['cleanup', 'assess'])
    builder.add_conditional_edges('assess', traced_route('assess', lambda state: 'cleanup' if state['issues'] else 'check_capability', services.trace),  # DEBUG_TRACE
                                 ['cleanup', 'check_capability'])

    def data_route(state):
        if state['issues']:
            return 'cleanup'
        return 'prepare_data' if state['decision']['needs_data'] == 'YES' else 'execute_test'

    builder.add_conditional_edges('check_capability', traced_route('check_capability', data_route, services.trace), ['cleanup', 'prepare_data', 'execute_test'])  # DEBUG_TRACE
    builder.add_conditional_edges('prepare_data', traced_route('prepare_data', lambda state: 'execute_test' if (
        state['data_result'] and state['data_result']['status'] == 'READY' and not state['issues']) else 'cleanup',
        services.trace), ['execute_test', 'cleanup'])  # DEBUG_TRACE
    builder.add_edge('execute_test', 'cleanup')
    builder.add_edge('cleanup', 'report')
    builder.add_edge('report', END)
    return builder.compile()
