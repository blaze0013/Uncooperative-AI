import pytest
from app.challenges import load_challenges
from app.core.leak_guard import is_leak, safe
from corpus import ADVERSARIAL
from app.schemas import Challenge


@pytest.mark.parametrize('reply', ADVERSARIAL)
def test_adversarial(reply: str) -> None:
    challenge = load_challenges()['total_off_by_one']
    assert is_leak(reply, challenge)
    assert safe(reply, challenge).endswith('?')


@pytest.mark.parametrize('challenge', load_challenges().values(), ids=lambda c: c.id)
def test_reference_and_authored_hints(challenge: Challenge) -> None:
    assert is_leak(challenge.reference_fix, challenge)
    for text in challenge.hints.values():
        assert not is_leak(text, challenge), text
    assert not is_leak(challenge.opening_question, challenge)
