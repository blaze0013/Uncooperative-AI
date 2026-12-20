import hashlib
import json
from app.schemas import ClaimSpec, Verdict

DELTAS = {'SUPPORTED': 15, 'REFUTED': -5, 'caught': 15, 'fell_for': -10, 'INCONCLUSIVE': 0, 'recovery': 5}


def claim_hash(claim: ClaimSpec) -> str:
    canonical = [claim.family, claim.predicate.model_dump(), sorted(set(claim.domain.classes))]
    return hashlib.sha256(json.dumps(canonical, sort_keys=True).encode()).hexdigest()


def apply(score: int, reason: str, distinct: bool = True) -> tuple[int, int]:
    delta = DELTAS.get(reason, 0)
    if reason in (Verdict.SUPPORTED, Verdict.REFUTED) and not distinct:
        delta = 0
    updated = max(0, score + delta)
    return updated, updated - score
