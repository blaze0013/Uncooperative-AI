$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
$env:PYTHONPATH = "backend"

& $py -c @"
import asyncio, os, time
from pathlib import Path
from dotenv import load_dotenv
from app.config import DEFAULT_GEMINI_BASE_URL, DEFAULT_GROQ_BASE_URL, LLM_TIMEOUT_SECONDS
from app.core.claim_extractor import extract
from app.llm.anthropic_llm import AnthropicLLM
from app.llm.openai_compat_llm import OpenAICompatLLM
from app.schemas import ClaimSpec

load_dotenv(Path('.env'))

async def main() -> int:
    targets = []
    if os.getenv('GROQ_API_KEY', '').strip() and os.getenv('GROQ_MODEL', '').strip():
        targets.append(('groq', OpenAICompatLLM(
            os.getenv('GROQ_API_KEY', '').strip(),
            os.getenv('GROQ_MODEL', '').strip(),
            os.getenv('GROQ_BASE_URL', '').strip() or DEFAULT_GROQ_BASE_URL,
            timeout=LLM_TIMEOUT_SECONDS,
        )))
    if os.getenv('GEMINI_API_KEY', '').strip() and os.getenv('GEMINI_MODEL', '').strip():
        targets.append(('gemini', OpenAICompatLLM(
            os.getenv('GEMINI_API_KEY', '').strip(),
            os.getenv('GEMINI_MODEL', '').strip(),
            os.getenv('GEMINI_BASE_URL', '').strip() or DEFAULT_GEMINI_BASE_URL,
            timeout=LLM_TIMEOUT_SECONDS,
        )))
    if os.getenv('LLM_API_KEY', '').strip():
        prov = (os.getenv('LLM_PROVIDER', 'openai') or 'openai').strip().lower()
        if prov == 'anthropic':
            targets.append(('anthropic', AnthropicLLM(
                os.getenv('LLM_API_KEY', '').strip(),
                os.getenv('LLM_MODEL') or 'claude-sonnet-4-5',
                os.getenv('LLM_BASE_URL') or 'https://api.anthropic.com/v1',
            )))
        else:
            targets.append(('openai', OpenAICompatLLM(
                os.getenv('LLM_API_KEY', '').strip(),
                os.getenv('LLM_MODEL') or 'gpt-4o-mini',
                os.getenv('LLM_BASE_URL') or 'https://api.openai.com/v1',
                timeout=LLM_TIMEOUT_SECONDS,
            )))
    if not targets:
        print('No live providers configured in .env; MockLLM is active.')
        return 0
    failed = 0
    for name, adapter in targets:
        t0 = time.perf_counter()
        try:
            claim = await extract('it never goes out of bounds', adapter)
            ms = int((time.perf_counter() - t0) * 1000)
            ok = isinstance(claim, ClaimSpec)
            print(f'{name}: {ms} ms | valid_schema={ok}')
            if not ok:
                failed += 1
        except Exception as exc:
            ms = int((time.perf_counter() - t0) * 1000)
            print(f'{name}: {ms} ms | valid_schema=False ({type(exc).__name__})')
            failed += 1
    return 1 if failed else 0

raise SystemExit(asyncio.run(main()))
"@
exit $LASTEXITCODE
