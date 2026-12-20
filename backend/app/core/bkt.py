from dataclasses import dataclass

CONCEPTS = ('bounds', 'termination', 'return_properties', 'edge_inputs')


def update(p_known: float, correct: bool) -> float:
    slip, guess, learn = 0.1, 0.2, 0.15
    numerator = p_known * ((1 - slip) if correct else slip)
    denominator = numerator + (1 - p_known) * (guess if correct else (1 - guess))
    posterior = numerator / denominator
    return posterior + (1 - posterior) * learn


@dataclass
class Mastery:
    p_known: float = 0.3
    observations: int = 0

    def observe(self, correct: bool) -> None:
        self.p_known = update(self.p_known, correct)
        self.observations += 1

    def public(self) -> dict:
        label = ('Not yet assessed' if not self.observations else 'Needs practice' if self.p_known < 0.4
                 else 'Developing' if self.p_known <= 0.7 else 'Strong')
        return {'p_known': round(self.p_known, 4), 'observations': self.observations, 'label': label}
