import pytest
from app.challenges import load_challenges
from app.core.patch_validator import validate_patch
from app.runner.base import RunRequest
from app.runner.subprocess_runner import SubprocessRunner
from app.schemas import Challenge


@pytest.mark.parametrize('challenge', load_challenges().values(), ids=lambda c: c.id)
def test_reference_and_buggy(challenge: Challenge) -> None:
    runner = SubprocessRunner()
    assert validate_patch(challenge.reference_fix, challenge, runner).passed
    result = runner.run_cases(RunRequest(code=challenge.buggy_code, entry_fn=challenge.entry_fn,
                                         cases=[t.args for t in challenge.hidden_tests]))
    assert result.infra_error is None, result.infra_error
    assert any(r.error or r.output != t.expected for r, t in zip(result.cases, challenge.hidden_tests))
