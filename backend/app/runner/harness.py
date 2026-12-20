"""Trusted child harness. Executed with -I -S, no application dependencies."""
import ast
import builtins
import contextlib
import copy
import io
import json
import os
import sys
import time


class BudgetExceeded(BaseException):
    pass


class OutputLimit(BaseException):
    pass


class CappedOutput(io.StringIO):
    def write(self, value: str) -> int:
        if self.tell() + len(value) > 65536:
            raise OutputLimit()
        return super().write(value)


class Observe(ast.NodeTransformer):
    def visit_Subscript(self, node: ast.Subscript) -> ast.expr:
        self.generic_visit(node)
        if isinstance(node.ctx, ast.Load) and not isinstance(node.slice, ast.Slice):
            return ast.copy_location(ast.Call(func=ast.Name(id='__observe', ctx=ast.Load()),
                                              args=[node.value, node.slice], keywords=[]), node)
        return node


def limits() -> None:
    if os.name == 'nt':
        # Trusted companion imported before learner code and absent from its namespace.
        import importlib.util
        spec = importlib.util.spec_from_file_location('windows_limits', os.path.join(os.path.dirname(__file__), 'windows_limits.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.apply_limits()
    else:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if hasattr(resource, 'RLIMIT_NPROC'):
            resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))


def main() -> None:
    payload = json.loads(sys.stdin.read(100000))
    try:
        limits()
    except Exception:
        sys.stdout.write(json.dumps({'cases': [], 'infra_error': 'SandboxLimitsUnavailable'}))
        return
    names = ('range len sum min max abs sorted reversed enumerate zip list tuple set dict '
             'int float bool str all any isinstance print ValueError TypeError').split()
    allowed = {name: getattr(builtins, name) for name in names}
    tree = ast.fix_missing_locations(Observe().visit(ast.parse(payload['code'])))
    program = compile(tree, '<learner>', 'exec')
    results: list[dict] = []
    for original in payload['cases']:
        steps = 0
        indices: list[int] = []
        deadline = time.monotonic() + 0.3

        def trace(frame: object, event: str, arg: object) -> object:
            nonlocal steps
            if event == 'line':
                steps += 1
                if steps > payload['max_steps'] or time.monotonic() > deadline:
                    raise BudgetExceeded()
            return trace

        def observe(container: object, index: object) -> object:
            if type(index) is int and len(indices) < 400:
                indices.append(index)
            return container[index]

        scope = {'__builtins__': allowed, '__observe': observe}
        result = {'input': original, 'output': None, 'second_output': None, 'error': None}
        try:
            with contextlib.redirect_stdout(CappedOutput()):
                sys.settrace(trace)
                exec(program, scope)
                result['output'] = scope[payload['entry_fn']](*copy.deepcopy(original))
                if payload.get('idempotent'):
                    result['second_output'] = scope[payload['entry_fn']](copy.deepcopy(result['output']))
        except BudgetExceeded:
            result['error'] = 'Timeout'
        except OutputLimit:
            result['error'] = 'OutputLimit'
        except BaseException as exc:
            result['error'] = type(exc).__name__
        finally:
            sys.settrace(None)
        result.update(steps=steps, indices=indices)
        try:
            encoded = json.dumps(result, allow_nan=False)
            if len(encoded) > 65536:
                raise ValueError('Output too large')
        except (ValueError, TypeError, RecursionError):
            result.update(output=None, second_output=None, error='OutputLimit')
        results.append(result)
    encoded = json.dumps({'cases': results, 'infra_error': None}, allow_nan=False)
    if len(encoded) > 65536:
        encoded = json.dumps({'cases': [], 'infra_error': 'OutputLimit'})
    sys.stdout.write(encoded + '\n')


if __name__ == '__main__':
    main()
