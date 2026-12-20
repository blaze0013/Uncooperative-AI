import pytest
from app.core.bkt import Mastery, update
from app.core.hint_governor import request
from app.core.scoring import apply, claim_hash
from app.schemas import ClaimSpec


def test_score_table_and_floor() -> None:
    assert apply(0, 'REFUTED') == (0, 0)
    assert apply(0, 'SUPPORTED') == (15, 15)
    assert apply(15, 'SUPPORTED', False) == (15, 0)
    assert apply(15, 'caught') == (30, 15)
    assert apply(30, 'fell_for') == (20, -10)
    assert apply(20, 'REFUTED') == (15, -5)
    assert apply(20, 'REFUTED', False) == (20, 0)
    assert apply(20, 'INCONCLUSIVE') == (20, 0)
    assert apply(20, 'recovery') == (25, 5)


def test_hint_transitions() -> None:
    assert not request(100, 8, 0, 3).granted
    first = request(0, 8, 0, 1)
    assert (first.granted, first.tokens, first.unlocked_level) == (True, 7, 1)
    assert not request(0, 7, 1, 2).granted
    second = request(15, 7, 1, 2)
    assert second.tokens == 6
    third = request(30, 6, 2, 3)
    assert third.tokens == 4
    assert not request(30, 4, 3, 4).granted
    assert request(40, 4, 3, 4).tokens == 2
    assert not request(60, 2, 4, 5).granted
    assert request(60, 3, 4, 5).tokens == 0
    assert request(0, 0, 5, 3).tokens == 0  # reread is free
    assert not request(100, 8, 0, 6).granted
    assert request(30, 8, 2, 3).tokens == 6  # explicit demo grant


def test_bkt_and_labels() -> None:
    assert update(0.3, True) == pytest.approx(0.70975609756)
    assert update(0.3, False) == pytest.approx(0.19322033898)
    value = Mastery()
    assert value.public()['label'] == 'Not yet assessed'
    value.observe(False)
    assert value.public()['label'] == 'Needs practice'
    value.observe(True)
    assert value.public()['label'] == 'Developing'


def test_distinct_claim_ignores_wording() -> None:
    first = ClaimSpec(family='bounds', predicate={'name': 'no_index_error'}, domain={'classes': ['singleton']})
    second = first.model_copy(update={'claim_text': 'Same meaning, different words'})
    assert claim_hash(first) == claim_hash(second)
