from app.llm.base import LLM
from app.llm.prompts import EXTRACTOR
from app.schemas import ClaimSpec


async def extract(text: str, llm: LLM) -> ClaimSpec | None:
    for _ in range(2):
        try:
            result = await llm.complete_json(EXTRACTOR, text, ClaimSpec.model_json_schema())
            claim = ClaimSpec.model_validate(result)
            claim.claim_text = text  # Never let the provider rewrite the learner's record.
            return claim if claim.confidence >= 0.5 else None
        except Exception:
            continue
    return None
