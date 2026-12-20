import pytest
from app.challenges import load_challenges
from app.core.claim_extractor import extract
from app.core.claim_verifier import verify
from app.core.domains import build_cases
from app.llm.mock_llm import MockLLM
from app.runner.subprocess_runner import SubprocessRunner
from app.schemas import Domain
from corpus import GOLDEN


@pytest.mark.parametrize('challenge_id,text,expected', GOLDEN)
async def test_golden(challenge_id: str, text: str, expected: str) -> None:
    challenge = load_challenges()[challenge_id]
    claim = await extract(text, MockLLM())
    evidence = verify(claim, challenge.buggy_code, challenge, SubprocessRunner())
    assert evidence.verdict.value == expected
    if evidence.verdict.value == 'SUPPORTED':
        assert 'not a proof' in evidence.detail


async def test_current_code_and_smallest_counterexample() -> None:
    challenge = load_challenges()['total_off_by_one']
    claim = await extract('it never goes out of bounds', MockLLM())
    result = verify(claim, challenge.buggy_code, challenge, SubprocessRunner())
    assert result.counterexample.input == [7]
    assert result.counterexample.error == 'IndexError'
    assert verify(claim, challenge.reference_fix, challenge, SubprocessRunner()).verdict == 'SUPPORTED'
    negative_claim = await extract('it never goes out of bounds on [-3] or [-9]', MockLLM())
    smallest = verify(negative_claim, challenge.buggy_code, challenge, SubprocessRunner())
    assert smallest.counterexample.input == [-9]


def test_domain_bound_seed_and_literals() -> None:
    challenge = load_challenges()['total_off_by_one']
    domain = Domain(classes=['random_small', 'large'], max_cases=10)
    first = build_cases(domain, challenge, 'Try [99, -3]')
    assert first == build_cases(domain, challenge, 'Try [99, -3]')
    assert first[0] == [[99, -3]]
    assert len(first) <= 10


async def test_domain_applicability_and_interpreted_as() -> None:
    challenges = load_challenges()
    factorial = challenges['factorial']
    for text in ('it works for an empty list', 'it works for duplicates'):
        claim = await extract(text, MockLLM())
        evidence = verify(claim, factorial.buggy_code, factorial, SubprocessRunner())
        assert evidence.verdict == 'INCONCLUSIVE'
        assert evidence.detail == "That kind of input doesn't apply to this function"
        assert 'inputs:' in evidence.interpreted_as

    total = challenges['total_off_by_one']
    bounds_claim = await extract('it never goes out of bounds', MockLLM())
    bounds_ev = verify(bounds_claim, total.buggy_code, total, SubprocessRunner())
    assert bounds_ev.interpreted_as == 'bounds · no IndexError · inputs: singleton'
