from app.schemas import Challenge


def diagnose(challenge: Challenge) -> str:
    return challenge.diagnosis_private


def debrief(challenge: Challenge) -> str:
    explanations = {
        'bounds': 'The failure involved a mismatch between the indexes visited and the valid positions in the input.',
        'termination': 'The failure involved a loop whose progress did not always approach its stopping condition.',
        'edge_inputs': 'The failure involved an assumption that did not hold for a boundary class of inputs.',
        'return_properties': 'The failure involved a result that did not satisfy the function contract.',
    }
    return explanations[challenge.concepts[0]] + ' Which observation most clearly distinguished the failing behavior?'
