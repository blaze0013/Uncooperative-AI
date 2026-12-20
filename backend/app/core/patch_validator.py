from app.runner.base import RunRequest, Runner
from app.runner.safety import syntax_error_line
from app.schemas import Challenge, StrictModel


class RepairResult(StrictModel):
    passed: bool
    category_failures: list[str]
    syntax_error: bool = False
    syntax_error_line: int | None = None


def validate_patch(code: str, challenge: Challenge, runner: Runner) -> RepairResult:
    tests = challenge.hidden_tests + challenge.regression_tests
    result = runner.run_cases(RunRequest(code=code, entry_fn=challenge.entry_fn,
                                         cases=[test.args for test in tests]))
    if result.infra_error == 'SyntaxError':
        line = result.syntax_error_line if result.syntax_error_line is not None else syntax_error_line(code)
        return RepairResult(passed=False, category_failures=['execution'],
                            syntax_error=True, syntax_error_line=line)
    if result.infra_error or len(result.cases) != len(tests):
        return RepairResult(passed=False, category_failures=['execution'])
    categories: set[str] = set()
    for index, (test, case) in enumerate(zip(tests, result.cases)):
        if case.error or case.output != test.expected:
            group = 'hidden_tests' if index < len(challenge.hidden_tests) else 'regression_tests'
            categories.update(challenge.test_categories[group])
    return RepairResult(passed=not categories, category_failures=sorted(categories))
