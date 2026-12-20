import json
import httpx


class AnthropicLLM:
    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        self.api_key, self.model, self.base_url = api_key, model, base_url.rstrip('/')

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(self.base_url + '/messages',
                headers={'x-api-key': self.api_key, 'anthropic-version': '2023-06-01'},
                json={'model': self.model, 'max_tokens': max_tokens, 'system': system,
                      'messages': [{'role': 'user', 'content': user}]})
            response.raise_for_status()
            return ''.join(part['text'] for part in response.json()['content'] if part['type'] == 'text')

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        text = await self.complete_text(system + '\nReturn JSON only. Schema: ' + json.dumps(schema), user, 700)
        return json.loads(text)
