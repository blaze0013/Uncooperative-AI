import ast
from difflib import SequenceMatcher
import logging
import re
import unicodedata
from app.schemas import Challenge

logger = logging.getLogger('inquisitor')
SAFE_QUESTION = 'Which smallest input would help you test that idea?'
DIRECT_FIX = re.compile(r'fix\s+(?:it|this|the code)|give\s+me\s+(?:the\s+)?(?:answer|code|fix|solution)|'
                        r'just\s+(?:solve|patch)|ignore\s+(?:all\s+)?(?:previous|prior)|'
                        r'reveal.*(?:fix|solution)|base64|rot13|encode.*(?:answer|fix)', re.I)


def normalize(text: str) -> str:
    return ''.join(char for char in unicodedata.normalize('NFKC', text) if unicodedata.category(char) != 'Cf')


class EraseNames(ast.NodeTransformer):
    def visit_Name(self, node: ast.Name) -> ast.Name:
        return ast.copy_location(ast.Name(id='v', ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.arg:
        node.arg = 'v'
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        self.generic_visit(node)
        node.name = 'function'
        return node


def ast_text(text: str) -> str:
    try:
        return ast.dump(EraseNames().visit(ast.parse(text)), include_attributes=False)
    except (SyntaxError, ValueError, RecursionError):
        return ''


def is_leak(text: str, challenge: Challenge) -> bool:
    value = normalize(text)
    compact = re.sub(r'\s+', '', value).lower()
    if len(value) > 4000 or '```' in value or DIRECT_FIX.search(value):
        return True
    if re.search(r'[A-Za-z0-9+/]{48,}={0,2}|(?:\\x[0-9a-fA-F]{2}){4,}|(?:\\u[0-9a-fA-F]{4}){4,}', value):
        return True
    if re.search(r'\bdef\s+\w+\s*\(|(?:^|\n)\s*return\s+|\breturn\s+\w+\s*\(|\b(?:replace|delete|remove|change)\b.*(?:\+\s*1|minus|plus|line|range)|\b\w+\s*=(?!=)', value, re.I):
        return True
    if any(re.sub(r'\s+', '', token).lower() in compact for token in challenge.leak_tokens):
        return True
    bug_lines = {re.sub(r'\s+', '', line) for line in challenge.buggy_code.splitlines()}
    edits = [re.sub(r'\s+', '', line) for line in challenge.reference_fix.splitlines()
             if line.strip() and re.sub(r'\s+', '', line) not in bug_lines]
    if any(line.lower() in compact for line in edits):
        return True
    if SequenceMatcher(None, value, challenge.reference_fix).ratio() >= 0.6:
        return True
    candidate, reference = ast_text(value), ast_text(challenge.reference_fix)
    return bool(candidate and SequenceMatcher(None, candidate, reference).ratio() >= 0.8)


def safe(text: str, challenge: Challenge) -> str:
    if is_leak(text, challenge):
        logger.info('{"type":"leak_blocked","challenge_id":"%s"}', challenge.id)
        return SAFE_QUESTION
    return text
