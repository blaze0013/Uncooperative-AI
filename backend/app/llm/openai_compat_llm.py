import json
import httpx


class OpenAICompatLLM:
    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        self.api_key, self.model, self.base_url = api_key, model, base_url.rstrip('/')

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(self.base_url + '/chat/completions',
                headers={'Authorization': f'Bearer {self.api_key}'},
                json={'model': self.model, 'max_tokens': max_tokens,
                      'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]})
            response.raise_for_status()
            return response.json()['choices'][0]['message']['content']

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        text = await self.complete_text(system + '\nReturn JSON only. Schema: ' + json.dumps(schema), user, 700)
        return json.loads(text)
