from app.schemas import Challenge


def diagnose(challenge: Challenge) -> str:
    return challenge.diagnosis_private
