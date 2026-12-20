from typing import Protocol
from pydantic import JsonValue


class LLM(Protocol):
    async def complete_json(self, system: str, user: str, schema: dict) -> dict: ...
    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str: ...
