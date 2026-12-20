from app.challenges import load_challenges
from app.core.bkt import Mastery


def _challenge_chips(challenge_id: str) -> list[str]:
    challenge = load_challenges().get(challenge_id)
    if not challenge:
        return []
    chips: list[str] = []
    fn = challenge.entry_fn
    for concept in challenge.concepts:
        chips.append(f'Trace {concept.replace("_", " ")} in {fn}()')
    for domain in challenge.input_spec.default_domains:
        chips.append(f'Test {domain.replace("_", " ")} inputs in {fn}()')
    return list(dict.fromkeys(chips))[:3]


def build_report(challenge_id: str, score: int, spent: int, mastery: dict[str, Mastery],
                 events: list[dict], attempts: int) -> dict:
    claims = [event['payload'] for event in events if event['type'] == 'evidence']
    assessed_families = set()
    for claim_ev in claims:
        if claim_ev.get('verdict') in ('SUPPORTED', 'REFUTED') and isinstance(claim_ev.get('claim'), dict):
            fam = claim_ev['claim'].get('family', '')
            assessed_families.add('return_properties' if fam == 'return_property' else fam)

    mastery_out: dict[str, dict] = {}
    for key, value in mastery.items():
        if key in assessed_families:
            mastery_out[key] = value.public()
        else:
            mastery_out[key] = {'p_known': 0.3, 'observations': 0, 'label': 'Not yet assessed'}

    has_supported = any(c.get('verdict') == 'SUPPORTED' for c in claims) and score > 0
    chips = _challenge_chips(challenge_id)
    return {
        'score': score,
        'tokens_spent': spent,
        'attempts': attempts,
        'evidence_backed': has_supported,
        'mastery': mastery_out,
        'claims': claims,
        'keep_questioning': chips,
        'recommended_next': [{'id': challenge_id, 'title': chip} for chip in chips],
    }
