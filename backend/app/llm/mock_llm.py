import json
import re


def extract_keywords(text: str) -> dict:
    lower = text.lower().replace('one element', 'one-element')
    classes = ['singleton']
    for words, domain in [(('empty',), 'empty'), (('negative',), 'negatives'),
                          (('duplicate',), 'duplicates'), (('all equal',), 'all_equal'),
                          (('random',), 'random_small'), (('two elements',), 'two_elements')]:
        if any(word in lower for word in words):
            classes = [domain]
            break
    if 'non-negative' in lower or 'nonnegative' in lower:
        classes = ['random_small']
    name, family, params, negated, confidence = 'no_exception_on', 'edge_inputs', {}, False, 1.0
    observed = re.search(r'(?:reads?|access(?:es)?|index)\s+(?:index\s+)?(-?\d+)', lower)
    if observed:
        name, family = 'index_within', 'bounds'
        params = {'index': int(observed.group(1)), 'raises': True}
    elif any(word in lower for word in ('out of bounds', 'index error', 'indexerror')):
        name, family = 'no_index_error', 'bounds'
        negated = not any(word in lower for word in ('never', 'no index', 'no out', 'not go', 'not run', "doesn't", 'without'))
    elif any(word in lower for word in ('infinite', 'never ends', 'terminate', 'timeout', 'hangs')):
        name, family = 'no_timeout', 'termination'
        negated = any(word in lower for word in ('infinite', 'never ends', 'not terminate', "doesn't terminate", 'hangs'))
    elif re.search(r'returns? (?:an? )?(int|float|list|bool|none)', lower):
        match = re.search(r'returns? (?:an? )?(int|float|list|bool|none)', lower)
        name, family = 'returns_type', 'return_property'
        params = {'type': 'NoneType' if match.group(1) == 'none' else match.group(1)}
    elif 'non-negative' in lower or 'nonnegative' in lower:
        name, family = 'non_negative', 'return_property'
    elif 'sorted' in lower:
        name, family = 'sorted_ascending', 'return_property'
    elif 'length' in lower:
        name, family = 'length_equals_input', 'return_property'
    elif 'sum' in lower:
        name, family = 'equals_sum', 'return_property'
    elif 'member' in lower or 'from the input' in lower:
        name, family = 'member_of_input', 'return_property'
    elif 'at least' in lower or 'maximum' in lower:
        name, family = 'ge_all_elements', 'return_property'
    elif not any(word in lower for word in ('empty', 'singleton', 'one-element', 'single element', 'negative', 'duplicate')):
        confidence = 0.0
    if name == 'no_exception_on':
        negated = any(word in lower for word in ('raises', 'exception', 'crashes', 'fails')) and not any(
            phrase in lower for phrase in ('no exception', 'never raises', 'without exception', "doesn't raise"))
    elif family == 'return_property' and re.search(r'\bnot\b|\bisn.t\b|\bdoesn.t\b', lower):
        negated = True
    return {'claim_text': text, 'family': family, 'predicate': {'name': name, 'params': params, 'negated': negated},
            'domain': {'classes': classes}, 'confidence': confidence}


class MockLLM:
    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        return extract_keywords(user)

    async def complete_text(self, system: str, user: str, max_tokens: int = 300) -> str:
        message = user
        try:
            payload = json.loads(user)
            if isinstance(payload, dict) and isinstance(payload.get('learner_message'), str):
                message = payload['learner_message']
        except Exception:
            pass
        normalized = ' '.join(message.strip().lower().replace('_', ' ').split())
        examples = {
            'bounds': 'Would you like to test a specific bounds claim, such as "for a one-element list it never goes out of bounds"?',
            'termination': 'Would you like to test a specific termination claim, such as "it always terminates for a singleton"?',
            'edge inputs': 'Would you like to test a specific edge-input claim, such as "it raises no exception on an empty list"?',
            'return properties': 'Would you like to test a specific return-property claim, such as "it always returns an int"?',
            'return property': 'Would you like to test a specific return-property claim, such as "it always returns an int"?',
        }
        if normalized in examples:
            return examples[normalized]
        return 'Which smallest input would test that idea?'
