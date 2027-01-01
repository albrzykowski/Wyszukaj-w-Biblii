"""CR-30: boolean query language — parser over the RAW query.

Grammar (precedence AND > OR, no parentheses in v1):

    query     := and_chain (OR and_chain)*
    and_chain := element (AND element)*
    element   := [NOT] atom          (NOT only after AND/OR)
    atom      := word | phrase | "literal"

Operators are recognized ONLY in upper case (AND/OR/NOT); lowercase
``and``/``or``/``not`` (and Polish words) are ordinary query words.
Quoted segments disable operator recognition (``"AND"`` searches the
word AND) and are otherwise neutral (quotes are stripped, ``"On"`` is
``On``). Consecutive non-operator tokens form ONE element (a phrase:
``ziemia sucha`` is a single adjacent-sequence term).

The parser runs BEFORE any normalization: case folding, diacritics and
lemmatization apply to term texts only, never to the grammar (lowering
``AND`` to ``and`` would silently change the query's meaning).

Syntax errors raise ValueError (the API layer turns it into HTTP 400).
An empty / whitespace-only query returns None (the caller answers
no_matches without model calls, CR-13).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

WORD_RE = re.compile(r"\w+")

_OPERATORS = {"AND": "and", "OR": "or", "NOT": "not"}


@dataclass(frozen=True, slots=True)
class Term:
    """Leaf: raw element text (quotes stripped), possibly negated."""

    text: str
    negated: bool = False


@dataclass(frozen=True, slots=True)
class And:
    children: tuple[Node, ...]


@dataclass(frozen=True, slots=True)
class Or:
    children: tuple[Node, ...]


Node = Term | And | Or


@dataclass(frozen=True, slots=True)
class _Token:
    kind: str  # "word" | "and" | "or" | "not"
    start: int  # offsets into the raw query (element text = raw slice)
    end: int


def parse_query(query: str) -> Node | None:
    """Parse the raw query; None when empty; ValueError on a syntax error."""
    tokens = _tokenize(query)
    if not tokens:
        return None
    return _Parser(query, tokens).parse()


def tree_has_words(node: Node) -> bool:
    """True when any leaf contains a word character (CR-13 wordless check)."""
    if isinstance(node, Term):
        return WORD_RE.search(node.text) is not None
    return any(tree_has_words(child) for child in node.children)


def _tokenize(query: str) -> list[_Token]:
    tokens: list[_Token] = []
    i = 0
    while i < len(query):
        token, i = _next_token(query, i)
        if token is not None:
            tokens.append(token)
    return tokens


def _next_token(query: str, i: int) -> tuple[_Token | None, int]:
    """One token from position i; None skips whitespace."""
    if query[i].isspace():
        return None, i + 1
    if query[i] == '"':
        end = query.find('"', i + 1)
        if end < 0:
            raise ValueError("query syntax error: unclosed quote")
        # the quoted span keeps its offsets; quotes are stripped when the
        # element text is sliced out (quotes are neutral)
        return _Token("word", i, end + 1), end + 1
    end = i
    while end < len(query) and not query[end].isspace() and query[end] != '"':
        end += 1
    return _Token(_OPERATORS.get(query[i:end], "word"), i, end), end


class _Parser:
    def __init__(self, query: str, tokens: list[_Token]) -> None:
        self._query = query
        self._tokens = tokens
        self._pos = 0

    def parse(self) -> Node:
        groups = [self._and_chain(first=True)]
        while self._peek("or"):
            self._pos += 1
            groups.append(self._and_chain(first=False))
        if self._pos != len(self._tokens):
            # e.g. a stray NOT between elements ("a NOT b") or a trailing AND
            raise ValueError("query syntax error: unexpected token")
        return groups[0] if len(groups) == 1 else Or(tuple(groups))

    def _and_chain(self, *, first: bool) -> Node:
        items = [self._element(allow_not=not first)]
        while self._peek("and"):
            self._pos += 1
            items.append(self._element(allow_not=True))
        return items[0] if len(items) == 1 else And(tuple(items))

    def _element(self, *, allow_not: bool) -> Term:
        negated = self._consume_not(allow_not)
        first = self._peek("word")
        if first is None:
            raise ValueError("query syntax error: expected a term")
        end = self._consume_run(first)
        return Term(text=self._query[first.start:end].replace('"', ""), negated=negated)

    def _consume_not(self, allow_not: bool) -> bool:
        if not self._peek("not"):
            return False
        if not allow_not:
            raise ValueError("query syntax error: NOT must follow AND/OR")
        self._pos += 1
        return True

    def _consume_run(self, first: _Token) -> int:
        # maximal run of adjacent words/phrases = one element
        end = first.end
        while (nxt := self._peek("word")) is not None:
            end = nxt.end
            self._pos += 1
        return end

    def _peek(self, kind: str) -> _Token | None:
        if self._pos < len(self._tokens) and self._tokens[self._pos].kind == kind:
            return self._tokens[self._pos]
        return None
