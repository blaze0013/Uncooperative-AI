from functools import lru_cache
from pathlib import Path

from app.schemas import Challenge


@lru_cache(maxsize=1)
def load_challenges() -> dict[str, Challenge]:
    challenges = [Challenge.model_validate_json(p.read_text(encoding='utf-8'))
                  for p in sorted(Path(__file__).parent.glob('*.json'))]
    challenges.sort(key=lambda c: (c.id != 'total_off_by_one', c.difficulty, c.id))
    return {challenge.id: challenge for challenge in challenges}
