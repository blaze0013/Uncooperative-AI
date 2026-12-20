from app.llm.base import LLM
from app.llm.prompts import EXTRACTOR
from app.schemas import ClaimSpec

STRICT_INSTRUCTION = '\nReturn only a JSON object, no prose, no code fences.'


async def extract(text: str, llm: LLM) -> ClaimSpec | None:
    for attempt in range(2):
        prompt = EXTRACTOR if attempt == 0 else EXTRACTOR + STRICT_INSTRUCTION
        try:
            result = await llm.complete_json(prompt, text, ClaimSpec.model_json_schema())
            claim = ClaimSpec.model_validate(result)
            claim.claim_text = text  # Never let the provider rewrite the learner's record.
            return claim if claim.confidence >= 0.5 else None
        except Exception:
            continue
    return None
