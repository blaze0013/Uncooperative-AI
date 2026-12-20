from dataclasses import dataclass
from app.core.claim_verifier import verify
from app.runner.base import Runner
from app.schemas import Challenge, ClaimSpec, Evidence, Verdict


@dataclass
class TrapState:
    state: str = 'pending'
    ignores: int = 0
    outcome: str | None = None
    recovery_available: bool = False

    def should_raise(self, supported: bool, turns: int) -> bool:
        return self.state == 'pending' and (supported or turns >= 4)


def evidence_refutes_trap(claim: ClaimSpec | None, evidence: Evidence, code: str,
                         challenge: Challenge, runner: Runner) -> bool:
    if claim is None or evidence.verdict != Verdict.SUPPORTED:
        return False
    false = challenge.trap.false_claim
    same_domains = bool(set(claim.domain.classes) & set(false.domain.classes))
    opposite = (claim.predicate.name == false.predicate.name
                and claim.predicate.params == false.predicate.params
                and claim.predicate.negated != false.predicate.negated)
    observed_failure = (false.predicate.name == 'no_index_error'
                        and claim.predicate.name == 'index_within' and claim.predicate.params.get('raises'))
    # An unrelated true claim cannot earn trap points.
    if not same_domains or not (opposite or observed_failure):
        return False
    return verify(false, code, challenge, runner).verdict == Verdict.REFUTED
