from app.core.domains import build_cases, case_size
from app.core.predicates import evaluate
from app.runner.base import RunRequest, Runner
from app.schemas import Challenge, ClaimSpec, Counterexample, Evidence, Verdict


def verify(claim: ClaimSpec | None, code: str, challenge: Challenge, runner: Runner) -> Evidence:
    unknown = Evidence(claim=claim, verdict=Verdict.INCONCLUSIVE,
                       detail='Which input and observable behavior would test your claim?')
    if claim is None or claim.confidence < 0.5:
        return unknown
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
                        cases_run=len(checks), counterexample=Counterexample(
                            input=case.input[0] if len(case.input) == 1 else case.input,
                            error=case.error, output=case.output, observed_indices=case.indices))
    if any(passed is None for _, passed in checks):
        unknown.cases_run = len(checks)
        return unknown
    return Evidence(claim=claim, verdict=Verdict.SUPPORTED, cases_run=len(checks),
                    detail=f'{len(checks)} sampled cases pass; not a proof.')
