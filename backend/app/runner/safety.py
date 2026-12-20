"""Deliberately small Python subset; all imports and reflective access are denied."""
import ast

CALLS = {'range', 'len', 'sum', 'min', 'max', 'abs', 'sorted', 'reversed', 'enumerate',
         'zip', 'list', 'tuple', 'set', 'dict', 'int', 'float', 'bool', 'str', 'all', 'any',
         'isinstance', 'print', 'ValueError', 'TypeError'}
METHODS = {'append', 'extend', 'pop', 'insert', 'remove', 'sort', 'reverse', 'count', 'index', 'copy'}


def syntax_error_line(code: str) -> int | None:
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return exc.lineno
    except (ValueError, RecursionError):
        return None
    return None


def check_code(code: str, entry_fn: str) -> str | None:
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        return 'SyntaxError'
    functions = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    if entry_fn not in functions:
        return 'MissingEntryFunction'
    if any(not isinstance(n, ast.FunctionDef) for n in tree.body):
        return 'OnlyFunctionDefinitionsAllowed'
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.Global, ast.Nonlocal,
                          ast.AsyncFunctionDef, ast.With, ast.AsyncWith, ast.Try)):
            return 'UnsafeSyntax'
        if isinstance(n, ast.FunctionDef) and (n.decorator_list or n.args.defaults or n.args.kw_defaults and any(n.args.kw_defaults)):
            return 'UnsafeFunctionDefinition'
        if isinstance(n, ast.Name) and n.id.startswith('_'):
            return 'PrivateAccessDenied'
        if isinstance(n, ast.Attribute) and n.attr not in METHODS:
            return 'AttributeAccessDenied'
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name) and n.func.id not in CALLS | functions:
                return 'CallDenied'
            if not isinstance(n.func, (ast.Name, ast.Attribute)):
                return 'IndirectCallDenied'
        if isinstance(n, (ast.Pow, ast.LShift, ast.RShift)):
            return 'UnboundedArithmeticDenied'
        if isinstance(n, ast.Constant) and isinstance(n.value, (str, int)) and len(str(n.value)) > 1000:
            return 'ConstantTooLarge'
    return None
