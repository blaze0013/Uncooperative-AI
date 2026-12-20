from app.runner.base import CaseResult
from app.schemas import Predicate


def evaluate(predicate: Predicate, case: CaseResult) -> bool | None:
    name, params = predicate.name, predicate.params
    if name in ('no_timeout', 'terminates_within'):
        answer = case.error != 'Timeout'
    elif case.error in ('Timeout', 'MemoryError', 'OutputLimit'):
        return None
    elif name == 'no_index_error':
        if case.error not in (None, 'IndexError'):
            return None
        answer = case.error != 'IndexError'
    elif name == 'no_key_error':
        if case.error not in (None, 'KeyError'):
            return None
        answer = case.error != 'KeyError'
    elif name == 'index_within':
        answer = params['index'] in case.indices
        if params.get('raises'):
            answer = answer and case.error == 'IndexError'
    elif name == 'no_exception_on':
        answer = case.error is None
    elif case.error:
        answer = False
    else:
        output = case.output
        elements = [value for arg in case.input for value in (arg if isinstance(arg, list) else [arg])]
        if name == 'returns_type':
            answer = type(output).__name__ == params['type']
        elif name == 'non_negative':
            answer = type(output) in (int, float) and output >= 0
        elif name == 'member_of_input':
            answer = output in elements
        elif name == 'sorted_ascending':
            answer = isinstance(output, list) and all(a <= b for a, b in zip(output, output[1:]))
        elif name == 'length_equals_input':
            answer = isinstance(output, list) and len(output) == len(elements)
        elif name == 'equals_sum':
            answer = output == sum(elements)
        elif name == 'ge_all_elements':
            answer = type(output) in (int, float) and all(output >= value for value in elements)
        elif name == 'idempotent':
            answer = output == case.second_output
        else:
            return None
    return not answer if predicate.negated else answer
