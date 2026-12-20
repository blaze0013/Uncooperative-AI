import ast
import json
import random
import re
from pydantic import JsonValue
from app.schemas import Challenge, Domain


LIST_ONLY_DOMAINS = frozenset({'empty', 'duplicates', 'all_equal', 'sorted', 'reverse_sorted'})


def valid_classes(classes: list[str], challenge: Challenge) -> list[str]:
    if 'list[int]' in challenge.input_spec.arg_types:
        return list(classes)
    return [name for name in classes if name not in LIST_ONLY_DOMAINS]


def literal_cases(text: str, challenge: Challenge) -> list[list[JsonValue]]:
    cases: list[list[JsonValue]] = []
    for token in re.findall(r'\[[\s\d,+-]*\]', text)[:5]:
        try:
            value = ast.literal_eval(token)
            if isinstance(value, list) and len(value) <= 200 and all(type(x) is int and abs(x) <= 10000 for x in value):
                if challenge.input_spec.arg_types == ['list[int]']:
                    cases.append([value])
        except (SyntaxError, ValueError, MemoryError, RecursionError):
            continue
    return cases


def build_cases(domain: Domain, challenge: Challenge, text: str = '') -> list[list[JsonValue]]:
    rng = random.Random(domain.seed)
    lists: dict[str, list[list[int]]] = {
        'empty': [[]], 'singleton': [[7]], 'two_elements': [[3, 5]],
        'negatives': [[-5, -2], [-1], [-9, -3, -7]], 'zeros': [[0, 0], [0]],
        'duplicates': [[1, 3, 3], [2, 2]], 'all_equal': [[2, 2], [7, 7, 7]],
        'sorted': [[1, 2, 4, 8]], 'reverse_sorted': [[8, 4, 2, 1]],
        'large': [list(range(200))],
        'random_small': [[rng.randint(-5, 9) for _ in range(rng.randint(0, 8))] for _ in range(24)],
    }
    ints = {'empty': [0], 'singleton': [1], 'two_elements': [3], 'negatives': [-1, -4],
            'zeros': [0], 'duplicates': [2], 'all_equal': [3], 'sorted': [4, 5],
            'reverse_sorted': [5, 4], 'large': [30], 'random_small': list(range(0, 9))}
    cases: list[list[JsonValue]] = []
    for name in valid_classes(domain.classes, challenge):
        if challenge.input_spec.arg_types == ['int']:
            cases.extend([[value] for value in ints[name]])
        elif challenge.entry_fn == 'binary_search':
            for values in lists[name]:
                ordered = sorted(set(values))
                targets = [ordered[0], ordered[-1] + 1] if ordered else [0]
                cases.extend([[ordered, target] for target in targets])
        elif challenge.entry_fn == 'merge_sorted':
            for values in lists[name]:
                cases.extend([[sorted(values), [2, 6]], [[], sorted(values)]])
        else:
            cases.extend([[values] for values in lists[name]])
    # Explicit learner inputs are evidence, never executable expressions.
    cases = literal_cases(text, challenge) + challenge.input_spec.extra_cases + cases
    unique = {json.dumps(args, sort_keys=True): args for args in cases}
    return list(unique.values())[:domain.max_cases]


def case_size(args: list[JsonValue]) -> tuple[int, tuple[tuple[int, ...], ...]]:
    size = sum(len(value) if isinstance(value, list) else abs(value) if type(value) is int else 1 for value in args)
    # Generated inputs contain only integer scalars and integer lists. Numeric
    # tuples preserve lexicographic ordering, unlike serialized negative numbers.
    numeric = tuple(tuple(value) if isinstance(value, list) else (value,) for value in args)
    return size, numeric
