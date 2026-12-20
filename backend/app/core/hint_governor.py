from dataclasses import dataclass

LEVELS = {1: (0, 1), 2: (10, 1), 3: (25, 2), 4: (40, 2), 5: (60, 3)}
NAMES = {1: 'Direction', 2: 'Concept', 3: 'Evidence', 4: 'Location', 5: 'Strategy'}


@dataclass(frozen=True)
class HintDecision:
    granted: bool
    reason: str
    tokens: int
    unlocked_level: int


def request(score: int, tokens: int, unlocked: int, level: int) -> HintDecision:
    if level not in LEVELS:
        return HintDecision(False, 'Unknown hint level.', tokens, unlocked)
    if level <= unlocked:
        return HintDecision(True, 'Already unlocked.', tokens, unlocked)
    if level != unlocked + 1:
        return HintDecision(False, 'Unlock hints in order.', tokens, unlocked)
    minimum, cost = LEVELS[level]
    if score < minimum:
        return HintDecision(False, f'You need a score of {minimum}.', tokens, unlocked)
    if tokens < cost:
        return HintDecision(False, 'Not enough tokens.', tokens, unlocked)
    return HintDecision(True, 'Hint unlocked.', tokens - cost, level)


def ladder(score: int, tokens: int, unlocked: int) -> list[dict]:
    return [{'level': level, 'name': NAMES[level], 'min_score': minimum, 'cost': cost,
             'status': 'unlocked' if level <= unlocked else 'available'
             if level == unlocked + 1 and score >= minimum and tokens >= cost else 'locked'}
            for level, (minimum, cost) in LEVELS.items()]
