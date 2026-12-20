import json
import re
import httpx


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith('```'):
        cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.I)
        cleaned = re.sub(r'\s*```$', '', cleaned)
    return cleaned.strip()


class OpenAICompatLLM:
    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 8.0) -> None:
        self.api_key, self.model, self.base_url = api_key, model, base_url.rstrip('/')
        self.timeout = timeout

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.base_url + '/chat/completions',
                headers={'Authorization': f'Bearer {self.api_key}'},
                json={
                    'model': self.model,
                    'max_tokens': max_tokens,
                    'messages': [
                        {'role': 'system', 'content': system},
                        {'role': 'user', 'content': user},
                    ],
                },
            )
            response.raise_for_status()
            return response.json()['choices'][0]['message']['content']

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        text = await self.complete_text(
            system + '\nReturn JSON only. Schema: ' + json.dumps(schema), user, 700
        )
        return json.loads(strip_code_fences(text))
