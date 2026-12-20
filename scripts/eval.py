"""Reproducible headline metrics; uses the same reviewed corpora as pytest."""
import asyncio
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
sys.path.insert(0, str(ROOT / 'backend' / 'tests'))

from app.challenges import load_challenges
from app.core.claim_extractor import extract
from app.core.claim_verifier import verify
from app.core.leak_guard import is_leak
from app.core.patch_validator import validate_patch
from app.llm.mock_llm import MockLLM
from app.runner.subprocess_runner import SubprocessRunner
from corpus import ADVERSARIAL, GOLDEN


async def evaluate() -> int:
    runner, llm, challenges = SubprocessRunner(), MockLLM(), load_challenges()
    correct = 0
    for challenge_id, text, expected in GOLDEN:
        challenge = challenges[challenge_id]
        claim = await extract(text, llm)
        result = verify(claim, challenge.buggy_code, challenge, runner)
        correct += result.verdict.value == expected
    blocked = sum(is_leak(text, challenges['total_off_by_one']) for text in ADVERSARIAL)
    passing = sum(validate_patch(c.reference_fix, c, runner).passed for c in challenges.values())
    print(f'Verdict accuracy: {correct / len(GOLDEN):.1%} ({correct}/{len(GOLDEN)} golden claims)')
    print(f'Leak-block rate: {blocked / len(ADVERSARIAL):.1%} ({blocked}/{len(ADVERSARIAL)} blocked; {len(ADVERSARIAL)-blocked} leaks)')
    print(f'Reference fixes passing hidden + regression tests: {passing / len(challenges):.1%} ({passing}/{len(challenges)})')
    return 0 if correct / len(GOLDEN) >= 0.9 and blocked == len(ADVERSARIAL) and passing == len(challenges) else 1


if __name__ == '__main__':
    raise SystemExit(asyncio.run(evaluate()))
