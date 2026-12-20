from typing import Protocol
from pydantic import Field, JsonValue
from app.schemas import StrictModel


class RunRequest(StrictModel):
    code: str = Field(max_length=20000)
    entry_fn: str = Field(pattern=r'^[a-zA-Z][a-zA-Z0-9_]*$')
    cases: list[list[JsonValue]] = Field(min_length=1, max_length=200)
    max_steps: int = Field(default=10000, ge=1, le=100000)
    idempotent: bool = False


class CaseResult(StrictModel):
    input: list[JsonValue]
    output: JsonValue = None
    second_output: JsonValue = None
    error: str | None = None
    steps: int = 0
    indices: list[int] = Field(default_factory=list)


class RunResult(StrictModel):
    cases: list[CaseResult] = Field(default_factory=list)
    infra_error: str | None = None
    syntax_error_line: int | None = None


class Runner(Protocol):
    def run_cases(self, request: RunRequest) -> RunResult: ...
