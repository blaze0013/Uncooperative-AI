from app.challenges import load_challenges
from app.core.bkt import Mastery


def build_report(challenge_id: str, score: int, spent: int, mastery: dict[str, Mastery],
                 events: list[dict], attempts: int) -> dict:
    claims = [event['payload'] for event in events if event['type'] == 'evidence']
    weak = {concept for concept, value in mastery.items() if value.observations and value.p_known < 0.7}
    others = [c for c in load_challenges().values() if c.id != challenge_id]
    others.sort(key=lambda c: (not bool(set(c.concepts) & weak), c.difficulty, c.id))
    return {'score': score, 'tokens_spent': spent, 'attempts': attempts,
            'mastery': {key: value.public() for key, value in mastery.items()}, 'claims': claims,
            'recommended_next': [{'id': c.id, 'title': c.title} for c in others[:3]]}
