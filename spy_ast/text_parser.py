"""
text_parser.py
==============
Parse the SPY student text format into a SPY AST (tree of Node objects).

Student text grammar (inferred from LRS data and game source)
─────────────────────────────────────────────────────────────
program     → script+
script      → NAME '{' body '}'

body        → stmt*
stmt        → action ';'
            | repeat_stmt
            | if_stmt
            | while_stmt
            | forever_stmt

action      → 'forward' | 'turnleft' | 'turnright'
            | 'wait' | 'activate' | 'turnback'

repeat_stmt → 'repeat' '(' NUMBER ')' '{' body '}'
if_stmt     → 'if' '(' condition ')' '{' body '}'
            | 'if' '(' condition ')' '{' body '}' 'else' '{' body '}'
while_stmt  → 'while' '(' condition ')' '{' body '}'
forever_stmt→ 'forever' '{' body '}'

condition   → atom (('and' | 'or') atom)*
atom        → 'not' '(' condition ')'
            | '(' condition ')'
            | CAPTOR

CAPTOR      → 'wallfront' | 'wallleft' | 'wallright'
            | 'pathfront' | 'pathleft' | 'pathright'
            | 'enemy' | 'redarea' | 'fieldgate'
            | 'terminal' | 'exit' | 'player' | 'furniture'

Multiple scripts are separated by newlines:
    script1_name { body }
    script2_name { body }

The script name (e.g. "erty", "plok") is arbitrary student input and is
ignored for structural comparison — all scripts emit a "Script" node.
"""

import re
from .node import Node
from .constants import (
    ACTIONS, CAPTORS,
    LABEL_PROGRAM, LABEL_SCRIPT,
    action_label, repeat_label, captor_label,
    LABEL_IF, LABEL_IF_ELSE, LABEL_WHILE, LABEL_FOREVER,
    LABEL_CONDITION, LABEL_CONTAINER, LABEL_THEN, LABEL_ELSE,
    LABEL_COND_LEFT, LABEL_COND_RIGHT,
    LABEL_AND, LABEL_OR, LABEL_NOT,
)

# ── Tokeniser ─────────────────────────────────────────────────────────────────

_TOKEN_RE = re.compile(
    r"(\d+)"          # NUMBER
    r"|([a-zA-Z_]\w*)" # IDENTIFIER / keyword
    r"|([{}();])"     # single-char punctuation
)


def _tokenise(text: str) -> list[tuple[str, str]]:
    """Return a list of (kind, value) pairs, skipping whitespace."""
    tokens = []
    for m in _TOKEN_RE.finditer(text):
        if m.group(1):
            tokens.append(("NUMBER", m.group(1)))
        elif m.group(2):
            tokens.append(("IDENT", m.group(2).lower()))
        else:
            tokens.append(("PUNCT", m.group(3)))
    return tokens


# ── Parser ────────────────────────────────────────────────────────────────────

class _Parser:
    """Recursive-descent parser; pos advances through the token list."""

    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos = 0

    # -- token helpers --------------------------------------------------------

    def _peek(self) -> tuple | None:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def _peek_val(self) -> str | None:
        t = self._peek()
        return t[1] if t else None

    def _consume(self, expected_val: str | None = None) -> tuple:
        t = self._peek()
        if t is None:
            raise ParseError(f"Unexpected end of input (expected {expected_val!r})")
        if expected_val is not None and t[1] != expected_val:
            raise ParseError(f"Expected {expected_val!r}, got {t[1]!r}")
        self.pos += 1
        return t

    # -- grammar rules --------------------------------------------------------

    def parse_program(self) -> Node:
        scripts = []
        while self._peek() is not None:
            scripts.append(self._parse_script())
        return Node(LABEL_PROGRAM, children=scripts)

    def _parse_script(self) -> Node:
        # Consume script name (arbitrary identifier)
        self._consume()                # name
        self._consume("{")
        body_nodes = self._parse_body()
        self._consume("}")
        return Node(LABEL_SCRIPT, children=body_nodes)

    def _parse_body(self) -> list[Node]:
        stmts = []
        while self._peek_val() not in (None, "}"):
            stmts.append(self._parse_stmt())
        return stmts

    def _parse_stmt(self) -> Node:
        val = self._peek_val()
        if val in ACTIONS:
            return self._parse_action()
        if val == "repeat":
            return self._parse_repeat()
        if val == "if":
            return self._parse_if()
        if val == "while":
            return self._parse_while()
        if val == "forever":
            return self._parse_forever()
        # Unknown token — skip it defensively to avoid infinite loops
        self._consume()
        return Node(f"Unknown: {val}")

    def _parse_action(self) -> Node:
        kind, val = self._consume()
        canonical = ACTIONS[val]
        self._consume(";")
        return Node(action_label(canonical))

    def _parse_repeat(self) -> Node:
        self._consume("repeat")
        self._consume("(")
        _, n_str = self._consume()   # NUMBER
        self._consume(")")
        self._consume("{")
        body = self._parse_body()
        self._consume("}")
        return Node(repeat_label(int(n_str)), children=body)

    def _parse_if(self) -> Node:
        self._consume("if")
        self._consume("(")
        cond_node = self._parse_condition()
        self._consume(")")
        self._consume("{")
        then_body = self._parse_body()
        self._consume("}")

        if self._peek_val() == "else":
            self._consume("else")
            self._consume("{")
            else_body = self._parse_body()
            self._consume("}")
            cond_wrapper  = Node(LABEL_CONDITION,  children=[cond_node])
            then_wrapper  = Node(LABEL_THEN,        children=then_body)
            else_wrapper  = Node(LABEL_ELSE,        children=else_body)
            return Node(LABEL_IF_ELSE, children=[cond_wrapper, then_wrapper, else_wrapper])
        else:
            cond_wrapper = Node(LABEL_CONDITION, children=[cond_node])
            body_wrapper = Node(LABEL_CONTAINER, children=then_body)
            return Node(LABEL_IF, children=[cond_wrapper, body_wrapper])

    def _parse_while(self) -> Node:
        self._consume("while")
        self._consume("(")
        cond_node = self._parse_condition()
        self._consume(")")
        self._consume("{")
        body = self._parse_body()
        self._consume("}")
        cond_wrapper = Node(LABEL_CONDITION, children=[cond_node])
        body_wrapper = Node(LABEL_CONTAINER, children=body)
        return Node(LABEL_WHILE, children=[cond_wrapper, body_wrapper])

    def _parse_forever(self) -> Node:
        self._consume("forever")
        self._consume("{")
        body = self._parse_body()
        self._consume("}")
        return Node(LABEL_FOREVER, children=body)

    # -- condition grammar ----------------------------------------------------

    def _parse_condition(self) -> Node:
        """
        condition → atom (('and' | 'or') atom)*

        Because SPY always groups compound conditions with explicit parentheses
        around each operand (e.g. "(wallfront) or (fieldgate)"), left-to-right
        chaining is unambiguous and the grammar is effectively binary.
        """
        left = self._parse_atom()
        while self._peek_val() in ("and", "or"):
            op_val = self._peek_val()
            self._consume()
            right = self._parse_atom()
            label = LABEL_AND if op_val == "and" else LABEL_OR
            left_wrapper  = Node(LABEL_COND_LEFT,  children=[left])
            right_wrapper = Node(LABEL_COND_RIGHT, children=[right])
            left = Node(label, children=[left_wrapper, right_wrapper])
        return left

    def _parse_atom(self) -> Node:
        val = self._peek_val()
        if val == "not":
            self._consume("not")
            self._consume("(")
            inner = self._parse_condition()
            self._consume(")")
            return Node(LABEL_NOT, children=[inner])
        if val == "(":
            self._consume("(")
            inner = self._parse_condition()
            self._consume(")")
            return inner
        if val in CAPTORS:
            self._consume()
            return Node(captor_label(CAPTORS[val]))
        # Fallback: unknown captor-like identifier
        self._consume()
        return Node(captor_label(val.capitalize() if val else "Unknown"))


class ParseError(ValueError):
    pass


# ── Public API ────────────────────────────────────────────────────────────────

def parse_student_code(text: str) -> Node:
    """
    Parse a student program text (one or more scripts) into a Program AST node.

    Parameters
    ----------
    text : str
        Raw content from the LRS 'executed' event ObjectContent field.

    Returns
    -------
    Node   root of the Program tree

    Raises
    ------
    ParseError   if tokenisation yields no tokens (empty/whitespace-only text)
    """
    text = text.strip()
    if not text:
        raise ParseError("Empty program text")
    tokens = _tokenise(text)
    if not tokens:
        raise ParseError("No tokens found in program text")
    parser = _Parser(tokens)
    return parser.parse_program()
