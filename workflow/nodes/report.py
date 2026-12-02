from workflow.result import final_result


def summarize(state, services):
    return {'final_result': final_result(state)}
