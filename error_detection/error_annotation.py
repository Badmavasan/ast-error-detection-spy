"""
error_annotation.py
===================
Translate Zhang-Shasha edit operations (insert / delete / update) on SPY AST
nodes into meaningful, pedagogically-oriented error tags.

Each error is returned as a tuple:
    (error_tag, current_value_or_None, new_value_or_None, context_path_str)

The context_path_str is built from the node's path in the solution tree
(for inserts) or the student tree (for deletes / updates), with array
indices stripped so paths are structurally stable across submissions.
"""

import re
from .constants import (
    MISSING_ACTION, UNNECESSARY_ACTION, WRONG_ACTION,
    MISSING_REPEAT, UNNECESSARY_REPEAT, WRONG_REPEAT_COUNT,
    MISSING_IF, UNNECESSARY_IF,
    MISSING_IF_ELSE, UNNECESSARY_IF_ELSE,
    MISSING_WHILE, UNNECESSARY_WHILE,
    MISSING_FOREVER, UNNECESSARY_FOREVER,
    WRONG_CONDITION, WRONG_LOGIC_OP,
    WRONG_NESTING, MISSING_SCRIPT, UNNECESSARY_SCRIPT,
)

# ── Helpers ────────────────────────────────────────────────────────────────────

_INDEX_RE = re.compile(r"\[\d+\]")


def _strip_index(s: str) -> str:
    return _INDEX_RE.sub("", s)


def _path_str(path: list) -> str:
    return " > ".join(_strip_index(str(p)) for p in path)


def _node_kind(label: str) -> str:
    """Return the structural kind of an AST node label.

    Examples:
        "Action: Forward"  → "ACTION"
        "Repeat: 4"        → "REPEAT"
        "Captor: WallFront"→ "CAPTOR"
        "If"               → "IF"
    """
    if label is None:
        return ""
    base = _strip_index(label).split(":", 1)[0].strip().upper()
    return base


def _node_value(label: str) -> str | None:
    """Return the part after ":" in a label, or None."""
    if label and ":" in label:
        return label.split(":", 1)[1].strip()
    return None


# ── High-level suppression rules ───────────────────────────────────────────────

def _rule_suppress_children_of(trigger_tag: str, trigger_kind: str):
    """
    If a node of kind trigger_kind is flagged with trigger_tag, suppress any
    other errors whose context path starts with that node's context.
    """
    def rule(errors):
        trigger_contexts = {
            (_strip_index(e[3]) if e[3] else "")
            for e in errors if e[0] == trigger_tag
        }
        if not trigger_contexts:
            return errors
        filtered = []
        for e in errors:
            ctx = _strip_index(e[3] or "")
            if e[0] == trigger_tag:
                filtered.append(e)
                continue
            if any(ctx.startswith(tc + " > ") for tc in trigger_contexts):
                continue
            filtered.append(e)
        return filtered
    return rule


def _apply_suppression_rules(errors: list) -> list:
    rules = [
        _rule_suppress_children_of(UNNECESSARY_REPEAT,  "REPEAT"),
        _rule_suppress_children_of(MISSING_REPEAT,      "REPEAT"),
        _rule_suppress_children_of(UNNECESSARY_IF,      "IF"),
        _rule_suppress_children_of(MISSING_IF,          "IF"),
        _rule_suppress_children_of(UNNECESSARY_WHILE,   "WHILE"),
        _rule_suppress_children_of(MISSING_WHILE,       "WHILE"),
        _rule_suppress_children_of(UNNECESSARY_FOREVER, "FOREVER"),
        _rule_suppress_children_of(MISSING_FOREVER,     "FOREVER"),
        _rule_suppress_children_of(UNNECESSARY_ACTION,  "ACTION"),
        _rule_suppress_children_of(MISSING_ACTION,      "ACTION"),
    ]
    for rule in rules:
        errors = rule(errors)
    return errors


# ── Main annotation class ──────────────────────────────────────────────────────

class SPYErrorAnnotation:
    """
    Convert a list of Zhang-Shasha edit operations on SPY AST nodes into
    a deduplicated, filtered list of structured error tuples.
    """

    def annotate(self, ops: list) -> list:
        inserted_labels = {op["new"] for op in ops if op["type"] == "insert"}
        deleted_labels  = {op["current"] for op in ops if op["type"] == "delete"}

        errors = []
        errors.extend(self._detect_inserts(ops, deleted_labels))
        errors.extend(self._detect_deletes(ops, inserted_labels))
        errors.extend(self._detect_updates(ops))
        errors.extend(self._detect_repositions(ops))

        errors = list(dict.fromkeys(errors))   # deduplicate preserving order
        errors = _apply_suppression_rules(errors)
        return errors

    # -- inserts: things in the solution missing from the student -------------

    def _detect_inserts(self, ops: list, deleted_labels: set) -> list:
        errors = []
        for op in ops:
            if op["type"] != "insert":
                continue
            label = op["new"]
            if label in deleted_labels:
                continue   # it's a repositioning, handled separately
            kind  = _node_kind(label)
            value = _node_value(label)
            ctx   = _path_str(op["path"])

            if kind == "ACTION":
                errors.append((MISSING_ACTION, value, None, ctx))
            elif kind == "REPEAT":
                errors.append((MISSING_REPEAT, value, None, ctx))
            elif kind == "IF":
                errors.append((MISSING_IF, None, None, ctx))
            elif kind == "IFELSE":
                errors.append((MISSING_IF_ELSE, None, None, ctx))
            elif kind == "WHILE":
                errors.append((MISSING_WHILE, None, None, ctx))
            elif kind == "FOREVER":
                errors.append((MISSING_FOREVER, None, None, ctx))
            elif kind == "SCRIPT":
                errors.append((MISSING_SCRIPT, None, None, ctx))
            elif kind == "CAPTOR":
                errors.append((WRONG_CONDITION, None, value, ctx))
            elif kind in ("NOT", "AND", "OR"):
                errors.append((WRONG_LOGIC_OP, None, label, ctx))
        return errors

    # -- deletes: things the student wrote that are not in the solution -------

    def _detect_deletes(self, ops: list, inserted_labels: set) -> list:
        errors = []
        for op in ops:
            if op["type"] != "delete":
                continue
            label = op["current"]
            if label in inserted_labels:
                continue   # repositioning
            kind  = _node_kind(label)
            value = _node_value(label)
            ctx   = _path_str(op["path"])

            if kind == "ACTION":
                errors.append((UNNECESSARY_ACTION, value, None, ctx))
            elif kind == "REPEAT":
                errors.append((UNNECESSARY_REPEAT, value, None, ctx))
            elif kind == "IF":
                errors.append((UNNECESSARY_IF, None, None, ctx))
            elif kind == "IFELSE":
                errors.append((UNNECESSARY_IF_ELSE, None, None, ctx))
            elif kind == "WHILE":
                errors.append((UNNECESSARY_WHILE, None, None, ctx))
            elif kind == "FOREVER":
                errors.append((UNNECESSARY_FOREVER, None, None, ctx))
            elif kind == "SCRIPT":
                errors.append((UNNECESSARY_SCRIPT, None, None, ctx))
            elif kind == "CAPTOR":
                errors.append((WRONG_CONDITION, value, None, ctx))
            elif kind in ("NOT", "AND", "OR"):
                errors.append((WRONG_LOGIC_OP, label, None, ctx))
        return errors

    # -- updates: same structural position, different label ------------------

    def _detect_updates(self, ops: list) -> list:
        errors = []
        for op in ops:
            if op["type"] != "update":
                continue
            cur   = op["current"]
            new   = op["new"]
            ctx   = _path_str(op["path"])
            cur_kind  = _node_kind(cur)
            new_kind  = _node_kind(new)
            cur_value = _node_value(cur)
            new_value = _node_value(new)

            if cur_kind == "REPEAT" and new_kind == "REPEAT":
                errors.append((WRONG_REPEAT_COUNT, cur_value, new_value, ctx))

            elif cur_kind == "ACTION" and new_kind == "ACTION":
                errors.append((WRONG_ACTION, cur_value, new_value, ctx))

            elif cur_kind == "CAPTOR" and new_kind == "CAPTOR":
                errors.append((WRONG_CONDITION, cur_value, new_value, ctx))

            elif cur_kind in ("AND", "OR", "NOT") or new_kind in ("AND", "OR", "NOT"):
                errors.append((WRONG_LOGIC_OP, cur, new, ctx))

            elif cur_kind != new_kind:
                # Structural kind changed (e.g. If → While) — emit missing/unnecessary pair
                tag_unnecessary = _kind_to_unnecessary(cur_kind)
                tag_missing     = _kind_to_missing(new_kind)
                if tag_unnecessary:
                    errors.append((tag_unnecessary, cur_value, None, ctx))
                if tag_missing:
                    errors.append((tag_missing, None, new_value, ctx))

        return errors

    # -- repositions: deleted from one place and inserted in another ----------

    def _detect_repositions(self, ops: list) -> list:
        deleted_map  = {op["current"]: op["path"] for op in ops if op["type"] == "delete"}
        inserted_map = {op["new"]:     op["path"] for op in ops if op["type"] == "insert"}

        errors = []
        for label in set(deleted_map) & set(inserted_map):
            kind = _node_kind(label)
            if kind not in ("ACTION", "REPEAT", "IF", "IFELSE", "WHILE", "FOREVER"):
                continue
            ctx = _path_str(inserted_map[label])
            errors.append((WRONG_NESTING, label, None, ctx))
        return errors


# ── Kind → tag mapping helpers ─────────────────────────────────────────────────

def _kind_to_missing(kind: str) -> str | None:
    return {
        "ACTION":  MISSING_ACTION,
        "REPEAT":  MISSING_REPEAT,
        "IF":      MISSING_IF,
        "IFELSE":  MISSING_IF_ELSE,
        "WHILE":   MISSING_WHILE,
        "FOREVER": MISSING_FOREVER,
    }.get(kind)


def _kind_to_unnecessary(kind: str) -> str | None:
    return {
        "ACTION":  UNNECESSARY_ACTION,
        "REPEAT":  UNNECESSARY_REPEAT,
        "IF":      UNNECESSARY_IF,
        "IFELSE":  UNNECESSARY_IF_ELSE,
        "WHILE":   UNNECESSARY_WHILE,
        "FOREVER": UNNECESSARY_FOREVER,
    }.get(kind)
