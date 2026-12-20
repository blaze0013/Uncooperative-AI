from app.schemas import Challenge


def diagnose(challenge: Challenge) -> str:
    return challenge.diagnosis_private


def debrief(challenge: Challenge, claims: list[str] | None = None) -> str:
    explanations = {
        'bounds': 'Root cause: the loop or index access stepped past the valid positions in the input.',
        'termination': 'Root cause: the loop condition allowed progress to move away from or miss its stopping state.',
        'edge_inputs': 'Root cause: an initial assumption failed on a boundary input class.',
        'return_properties': 'Root cause: the computed value missed part of the function contract.',
    }
    root = explanations.get(challenge.concepts[0], 'Root cause: the implementation violated a boundary or contract condition.')
    unique_claims = list(dict.fromkeys(c.strip() for c in (claims or []) if c and c.strip()))
    if unique_claims:
        summary = '; '.join(f'"{c}"' for c in unique_claims[:3])
        return f'{root} Claims that mattered: {summary}. Your repair resolves that behavior.'
    return f'{root} Your repair satisfies the hidden and regression checks.'
