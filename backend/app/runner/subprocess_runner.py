import os
from pathlib import Path
import subprocess
import sys
import tempfile

from app.runner.base import CaseResult, RunRequest, RunResult
from app.runner.safety import check_code


class SubprocessRunner:
    def run_cases(self, request: RunRequest) -> RunResult:
        error = check_code(request.code, request.entry_fn)
        if error:
            return RunResult(infra_error=error)
        environment = {key: os.environ[key] for key in ('SystemRoot', 'WINDIR') if key in os.environ}
        harness = Path(__file__).with_name('harness.py').resolve()
        try:
            with tempfile.TemporaryDirectory(prefix='inquisitor-') as directory:
                completed = subprocess.run(
                    [sys.executable, '-I', '-S', str(harness)], input=request.model_dump_json(),
                    capture_output=True, text=True, cwd=directory, env=environment,
                    timeout=4, creationflags=0x08000000 if os.name == 'nt' else 0)
            if completed.returncode:
                return RunResult(infra_error='ChildResourceLimit')
            if len(completed.stdout) > 1_000_000:
                return RunResult(infra_error='OutputLimit')
            return RunResult.model_validate_json(completed.stdout)
        except subprocess.TimeoutExpired:
            return RunResult(infra_error='GlobalTimeout')
        except (OSError, ValueError):
            return RunResult(infra_error='RunnerUnavailable')
