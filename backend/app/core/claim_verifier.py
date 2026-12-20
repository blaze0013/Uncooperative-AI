from app.core.domains import build_cases, case_size, valid_classes
from app.core.predicates import evaluate
from app.runner.base import RunRequest, Runner
from app.schemas import Challenge, ClaimSpec, Counterexample, Evidence, Verdict

_PREDICATE_LABELS = {
    'no_index_error': ('no IndexError', 'raises IndexError'),
    'no_key_error': ('no KeyError', 'raises KeyError'),
    'terminates_within': ('terminates within step budget', 'does not terminate in budget'),
    'no_timeout': ('terminates', 'never terminates'),
    'non_negative': ('non-negative result', 'negative result'),
    'member_of_input': ('result is in input', 'result not in input'),
    'sorted_ascending': ('sorted ascending', 'not sorted ascending'),
    'length_equals_input': ('length equals input', 'length differs from input'),
    'equals_sum': ('equals sum', 'does not equal sum'),
    'ge_all_elements': ('at least all elements', 'less than some element'),
    'idempotent': ('idempotent', 'not idempotent'),
    'no_exception_on': ('no exception', 'raises an exception'),
}


def format_interpreted_as(claim: ClaimSpec | None) -> str:
    if claim is None:
        return ''
    family = claim.family.replace('_', ' ')
    pred = claim.predicate
    if pred.name == 'index_within':
        pred_text = f"reads index {pred.params.get('index')}"
        if pred.params.get('raises'):
            pred_text += ' (raises IndexError)'
    elif pred.name == 'returns_type':
        type_name = pred.params.get('type')
        pred_text = f'does not return {type_name}' if pred.negated else f'returns {type_name}'
    elif pred.name in _PREDICATE_LABELS:
        pos, neg = _PREDICATE_LABELS[pred.name]
        pred_text = neg if pred.negated else pos
    else:
        pred_text = pred.name.replace('_', ' ')
    inputs = ', '.join(c.replace('_', ' ') for c in claim.domain.classes)
    return f'{family} · {pred_text} · inputs: {inputs}'


def verify(claim: ClaimSpec | None, code: str, challenge: Challenge, runner: Runner) -> Evidence:
    interpreted = format_interpreted_as(claim)
    unknown = Evidence(claim=claim, verdict=Verdict.INCONCLUSIVE, interpreted_as=interpreted,
                       detail='Which input and observable behavior would test your claim?')
    if claim is None or claim.confidence < 0.5:
        return unknown
    applicable = valid_classes(claim.domain.classes, challenge)
    if not applicable:
        return Evidence(claim=claim, verdict=Verdict.INCONCLUSIVE, interpreted_as=interpreted,
                        detail="That kind of input doesn't apply to this function")
    cases = build_cases(claim.domain, challenge, claim.claim_text)
    if not cases:
        return unknown
    result = runner.run_cases(RunRequest(code=code, entry_fn=challenge.entry_fn, cases=cases,
                                         max_steps=int(claim.predicate.params.get('max_steps', 10000)),
                                         idempotent=claim.predicate.name == 'idempotent'))
    if result.infra_error or len(result.cases) != len(cases):
        unknown.detail = 'The execution could not be checked safely. Can you simplify the code or claim?'
        return unknown
    checks = [(case, evaluate(claim.predicate, case)) for case in result.cases]
    failures = [case for case, passed in checks if passed is False]
    if failures:
        case = min(failures, key=lambda item: case_size(item.input))
        return Evidence(claim=claim, verdict=Verdict.REFUTED, detail='A sampled input contradicts this claim.',
                        interpreted_as=interpreted,
                        cases_run=len(checks), counterexample=Counterexample(
                            input=case.input[0] if len(case.input) == 1 else case.input,
                            error=case.error, output=case.output, observed_indices=case.indices))
    if any(passed is None for _, passed in checks):
        unknown.cases_run = len(checks)
        return unknown
    count = len(checks)
    noun = 'case passes' if count == 1 else 'cases pass'
    return Evidence(claim=claim, verdict=Verdict.SUPPORTED, cases_run=count,
                    interpreted_as=interpreted,
                    detail=f'{count} sampled {noun}; not a proof.')
