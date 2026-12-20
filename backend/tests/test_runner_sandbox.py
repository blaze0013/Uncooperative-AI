import time
import pytest
from app.challenges import load_challenges
from app.core.patch_validator import validate_patch
from app.runner.base import RunRequest
from app.runner.subprocess_runner import SubprocessRunner


@pytest.mark.parametrize('code', [
    'def f(x):\n    import os\n    return os.getcwd()',
    'def f(x):\n    return open("secret.txt").read()',
    'def f(x):\n    while True:\n        x += 1',
    'def f(x):\n    return [0] * 1000000000',
    'def f(x):\n    import os\n    return os.fork()',
    'def f(x):\n    return ().__class__.__base__.__subclasses__()',
    'def f(x):\n    import socket\n    return socket.socket()',
    'def f(x):\n    return eval(x)',
    'def f(x):\n    while True:\n        print("x" * 50000)',
])
def test_hostile_program_is_bounded(code: str) -> None:
    start = time.monotonic()
    result = SubprocessRunner().run_cases(RunRequest(code=code, entry_fn='f', cases=[[1]]))
    assert time.monotonic() - start < 6
    assert result.infra_error or result.cases[0].error


def test_real_index_trace() -> None:
    result = SubprocessRunner().run_cases(RunRequest(
        code='def f(arr):\n    return arr[1]', entry_fn='f', cases=[[[7]]]))
    assert result.infra_error is None
    assert result.cases[0].indices == [1]
    assert result.cases[0].error == 'IndexError'


@pytest.mark.parametrize('code,expected_line', [
    ('def total(arr):\n    for i in range(len(arr))\n        pass\n    return 0\n', 2),
    ('def total(arr):\n    s = 0\n    s += sum(arr\n    return s\n', 3),
])
def test_syntax_error_reports_line_number(code: str, expected_line: int) -> None:
    runner = SubprocessRunner()
    run = runner.run_cases(RunRequest(code=code, entry_fn='total', cases=[[[1]]]))
    assert run.infra_error == 'SyntaxError'
    assert run.syntax_error_line == expected_line

    challenge = load_challenges()['total_off_by_one']
    repair = validate_patch(code, challenge, runner)
    assert repair.passed is False
    assert repair.syntax_error is True
    assert repair.syntax_error_line == expected_line
