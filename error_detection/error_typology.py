"""
error_typology.py
=================
Layer 2 (Pedagogical Typology) for SPY error detection.

Takes the Layer 1 structural error list produced by SPYErrorAnnotation and
maps each error — using its tag and context path — to a set of finer-grained,
pedagogically-meaningful category tags.

The mapping is informed by:
  1. The context path embedded in each L1 error (tells us WHERE the error is:
     inside a repeat, inside a while, nested repeat, etc.)
  2. The solution program structure (optional — needed to distinguish REP from
     NREP for outer-level count errors, and to detect WHILE_AFTER_SEQ actions).
  3. Cross-error analysis (e.g. NREP_COUNTS_INVERTED requires two WRONG_REPEAT_COUNT
     errors whose values are mutually swapped).

Level families / groups
-----------------------
  SEQ   – flat sequential programs (actions only, no loops or conditionals)
  REP   – single-repeat programs (one Repeat block, possibly with If inside)
  NREP  – nested-repeat programs (outer Repeat containing inner Repeat)
  IF    – conditional programs (If/IfElse blocks, at top level or inside Repeat)
  WHILE – while-loop programs
  WIF   – while + if inside (compound control flow)
  COND  – compound condition errors (And / Or / Not)
  MS    – multi-script programs (collaborateur / multi-robot levels)
  STRUCT– structural / cross-cutting (wrong nesting)

Public API
----------
    get_spy_typology(l1_errors, solution_prog=None) -> list[str]
"""

from __future__ import annotations

import re

from .constants import (
    # ── L1 tags ────────────────────────────────────────────────────────────────
    MISSING_ACTION, UNNECESSARY_ACTION, WRONG_ACTION,
    MISSING_REPEAT, UNNECESSARY_REPEAT, WRONG_REPEAT_COUNT,
    MISSING_IF, UNNECESSARY_IF,
    MISSING_IF_ELSE, UNNECESSARY_IF_ELSE,
    MISSING_WHILE, UNNECESSARY_WHILE,
    MISSING_FOREVER, UNNECESSARY_FOREVER,
    WRONG_CONDITION, WRONG_LOGIC_OP,
    WRONG_NESTING, MISSING_SCRIPT, UNNECESSARY_SCRIPT,

    # ── L2 tags ────────────────────────────────────────────────────────────────
    SEQ_ACTION_MISSING, SEQ_ACTION_UNNECESSARY, SEQ_ACTION_WRONG_TYPE,
    SEQ_ACTION_ORDER_ERROR,

    REP_MISSING, REP_UNNECESSARY,
    REP_COUNT_OFF_BY_ONE, REP_COUNT_FAR_OFF,
    REP_BODY_ACTION_MISSING, REP_BODY_ACTION_EXTRA, REP_BODY_ACTION_WRONG,
    REP_BODY_IF_MISSING, REP_BODY_IF_UNNECESSARY,

    NREP_OUTER_MISSING, NREP_INNER_MISSING,
    NREP_OUTER_COUNT_WRONG, NREP_INNER_COUNT_WRONG, NREP_COUNTS_INVERTED,
    NREP_INNER_BODY_ACTION_MISSING, NREP_INNER_BODY_ACTION_WRONG,
    NREP_INTER_ACTION_MISSING, NREP_INTER_ACTION_WRONG,

    IF_MISSING_TOP_LEVEL, IF_MISSING_IN_REPEAT, IF_WRONG_SENSOR,
    IF_BODY_ACTION_MISSING, IF_BODY_ACTION_WRONG,

    WHILE_MISSING, WHILE_UNNECESSARY,
    WHILE_WRONG_SENSOR, WHILE_MISSING_NOT, WHILE_UNNECESSARY_NOT,
    WHILE_WRONG_NEGATED_SENSOR,
    WHILE_BODY_ACTION_MISSING, WHILE_BODY_ACTION_EXTRA, WHILE_BODY_ACTION_WRONG,
    WHILE_AFTER_SEQ_ACTION_MISSING, WHILE_AFTER_SEQ_ACTION_WRONG,

    WIF_IF_MISSING, WIF_IF_UNNECESSARY, WIF_IF_WRONG_SENSOR,
    WIF_IF_BODY_ACTION_MISSING, WIF_IF_BODY_ACTION_WRONG,
    WIF_MULTIPLE_IFS_ERROR,

    COND_MISSING_NOT, COND_UNNECESSARY_NOT, COND_WRONG_LOGIC_OP,
    COND_WRONG_SENSOR_LEFT, COND_WRONG_SENSOR_RIGHT,
    COND_MISSING_COMPOUND, COND_UNNECESSARY_COMPOUND,

    MS_MISSING_SCRIPT, MS_UNNECESSARY_SCRIPT,
    STRUCT_WRONG_NESTING,
)

# ── Regex helpers ──────────────────────────────────────────────────────────────

_REPEAT_RE = re.compile(r'Repeat: \d+')
_INDEX_RE  = re.compile(r'\[\d+\]')

_CONTROL_PART_LABELS = frozenset({
    'While', 'IfElse', 'If', 'Forever',
    'Container:', 'Condition:', 'ThenContainer:', 'ElseContainer:',
    'CondLeft:', 'CondRight:',
})


def _strip_index(s: str) -> str:
    return _INDEX_RE.sub('', s)


def _count_repeats(ctx: str) -> int:
    """Number of 'Repeat: N' segments in the context path."""
    return len(_REPEAT_RE.findall(ctx))


def _is_flat(ctx: str) -> bool:
    """True when the context path contains no control-flow constructs."""
    for part in ctx.split(' > '):
        p = part.strip()
        if p.startswith('Repeat:') or p in _CONTROL_PART_LABELS:
            return False
    return True


def _in_while_condition(ctx: str) -> bool:
    return 'While > Condition:' in ctx


def _in_while_body(ctx: str) -> bool:
    return 'While > Container:' in ctx


def _in_while_if_condition(ctx: str) -> bool:
    """True when inside an If-condition that is itself inside a While body."""
    return bool(re.search(r'While > Container: > (?:If|IfElse) > Condition:', ctx))


def _in_while_if_body(ctx: str) -> bool:
    """True when inside the body of an If that is inside a While body."""
    return bool(re.search(
        r'While > Container:.*?\b(?:If|IfElse)\b.*?(?:Container:|ThenContainer:|ElseContainer:)',
        ctx,
    ))


def _in_if_condition(ctx: str) -> bool:
    return bool(re.search(r'\b(?:If|IfElse)\b > Condition:', ctx))


def _in_if_body(ctx: str) -> bool:
    return bool(re.search(r'\b(?:If|IfElse)\b > (?:Container:|ThenContainer:|ElseContainer:)', ctx))


def _node_kind(label: str) -> str:
    if not label:
        return ''
    return label.split(':', 1)[0].strip().upper()


# ── Solution structure introspection ──────────────────────────────────────────

def _solution_features(prog) -> frozenset:
    """
    Walk the solution Program node and return a frozenset of structural
    feature strings.

    Features: 'has_repeat', 'has_nested_repeat', 'has_if', 'has_while',
              'has_while_if', 'has_rep_if', 'has_compound', 'has_not'.
    """
    if prog is None:
        return frozenset()

    features: set = set()

    def _walk(node, repeat_depth: int = 0, in_while: bool = False) -> None:
        lbl = node.label or ''
        if lbl.startswith('Repeat:'):
            repeat_depth += 1
            features.add('has_repeat')
            if repeat_depth >= 2:
                features.add('has_nested_repeat')
        elif lbl == 'While':
            in_while = True
            features.add('has_while')
        elif lbl in ('If', 'IfElse'):
            features.add('has_if')
            if in_while:
                features.add('has_while_if')
            if repeat_depth > 0:
                features.add('has_rep_if')
        elif lbl == 'And':
            features.add('has_compound')
        elif lbl == 'Or':
            features.add('has_compound')
        elif lbl == 'Not':
            features.add('has_not')

        for child in node.children:
            _walk(child, repeat_depth, in_while)

    _walk(prog)
    return frozenset(features)


# ── Cross-error analysis ───────────────────────────────────────────────────────

def _check_counts_inverted(l1_errors: list) -> bool:
    """
    Return True if the outer and inner repeat counts appear to be swapped.

    Condition: there is exactly one WRONG_REPEAT_COUNT at repeat-depth 1
    (outer) and one at depth ≥ 2 (inner), and the values are mutually
    exchanged (student_outer == solution_inner AND student_inner == solution_outer).
    """
    outer_entry = None
    inner_entry = None

    for tag, current, new, ctx in l1_errors:
        if tag != WRONG_REPEAT_COUNT or not current or not new:
            continue
        depth = _count_repeats(_strip_index(ctx or ''))
        try:
            s_val, sol_val = int(current), int(new)
        except (TypeError, ValueError):
            continue
        if depth == 1 and outer_entry is None:
            outer_entry = (s_val, sol_val)
        elif depth >= 2 and inner_entry is None:
            inner_entry = (s_val, sol_val)

    if outer_entry and inner_entry:
        s_out, sol_out = outer_entry
        s_in,  sol_in  = inner_entry
        if s_out == sol_in and s_in == sol_out:
            return True
    return False


# ── Public API ─────────────────────────────────────────────────────────────────

def get_spy_typology(
    l1_errors: list,
    solution_prog=None,
) -> list[str]:
    """
    Map a list of Layer-1 SPY error tuples to Layer-2 pedagogical typology tags.

    Parameters
    ----------
    l1_errors    : list of (tag, current, new, context) from SPYErrorAnnotation
    solution_prog: Node  optional solution Program node; enables better
                         disambiguation of REP vs NREP and WHILE_AFTER_SEQ errors.

    Returns
    -------
    Sorted list of unique L2 tag strings (may be empty).
    """
    if not l1_errors:
        return []

    # ── Gather solution features ───────────────────────────────────────────────
    sol = _solution_features(solution_prog)
    is_nrep      = 'has_nested_repeat' in sol
    has_while_sol = 'has_while' in sol
    has_wif       = 'has_while_if' in sol

    # ── Cross-error checks ─────────────────────────────────────────────────────
    nrep_inverted = is_nrep and _check_counts_inverted(l1_errors)

    # Count structural if-errors inside while body (for WIF_MULTIPLE_IFS_ERROR)
    _wif_if_structural = [
        e for e in l1_errors
        if e[0] in (MISSING_IF, UNNECESSARY_IF, MISSING_IF_ELSE, UNNECESSARY_IF_ELSE)
        and _in_while_body(_strip_index(e[3] or ''))
    ]

    result: set[str] = set()

    for tag, current, new, ctx in l1_errors:
        ctx = _strip_index(ctx or '')

        # ── Multi-script ──────────────────────────────────────────────────────
        if tag == MISSING_SCRIPT:
            result.add(MS_MISSING_SCRIPT)
            continue
        if tag == UNNECESSARY_SCRIPT:
            result.add(MS_UNNECESSARY_SCRIPT)
            continue

        # ── Wrong nesting (positional) ────────────────────────────────────────
        if tag == WRONG_NESTING:
            if _is_flat(ctx):
                result.add(SEQ_ACTION_ORDER_ERROR)
            else:
                result.add(STRUCT_WRONG_NESTING)
            continue

        # ── Logic operator errors ─────────────────────────────────────────────
        if tag == WRONG_LOGIC_OP:
            cur_kind = _node_kind(current or '')
            new_kind = _node_kind(new or '')

            if _in_while_condition(ctx):
                # Error is in the While condition
                if new_kind == 'NOT':
                    result.add(WHILE_MISSING_NOT)
                elif cur_kind == 'NOT':
                    result.add(WHILE_UNNECESSARY_NOT)
                elif new_kind in ('AND', 'OR'):
                    result.add(COND_MISSING_COMPOUND)
                elif cur_kind in ('AND', 'OR'):
                    result.add(COND_UNNECESSARY_COMPOUND)
                else:
                    result.add(COND_WRONG_LOGIC_OP)
            else:
                # Error is in an If condition (or general condition)
                if new_kind == 'NOT':
                    result.add(COND_MISSING_NOT)
                elif cur_kind == 'NOT':
                    result.add(COND_UNNECESSARY_NOT)
                elif new_kind in ('AND', 'OR'):
                    result.add(COND_MISSING_COMPOUND)
                elif cur_kind in ('AND', 'OR'):
                    result.add(COND_UNNECESSARY_COMPOUND)
                else:
                    result.add(COND_WRONG_LOGIC_OP)
            continue

        # ── Wrong captor / sensor ─────────────────────────────────────────────
        if tag == WRONG_CONDITION:
            if 'CondLeft:' in ctx:
                result.add(COND_WRONG_SENSOR_LEFT)
            elif 'CondRight:' in ctx:
                result.add(COND_WRONG_SENSOR_RIGHT)
            elif _in_while_condition(ctx):
                # While condition: check for Not in path
                if '> Not' in ctx or 'Not >' in ctx:
                    result.add(WHILE_WRONG_NEGATED_SENSOR)
                else:
                    result.add(WHILE_WRONG_SENSOR)
            elif _in_while_if_condition(ctx):
                result.add(WIF_IF_WRONG_SENSOR)
            elif _in_if_condition(ctx):
                result.add(IF_WRONG_SENSOR)
            continue

        # ── Repeat structural errors ──────────────────────────────────────────
        repeat_depth = _count_repeats(ctx)

        if tag == MISSING_REPEAT:
            if repeat_depth >= 2:
                result.add(NREP_INNER_MISSING)
            elif repeat_depth == 1 and is_nrep:
                # The solution's outer Repeat is in the context → outer absent
                # But if outer is present and inner missing, context has depth=2 (handled above)
                # depth=1 here means the outer repeat itself is missing (student has no repeats)
                # ... OR the outer repeat IS present but this is the inner repeat path
                # We rely on is_nrep: if we're still depth 1 it must be the outer
                result.add(NREP_OUTER_MISSING)
            else:
                result.add(REP_MISSING)
            continue

        if tag == UNNECESSARY_REPEAT:
            result.add(REP_UNNECESSARY)
            continue

        if tag == WRONG_REPEAT_COUNT:
            if nrep_inverted:
                result.add(NREP_COUNTS_INVERTED)
            elif repeat_depth >= 2:
                result.add(NREP_INNER_COUNT_WRONG)
            elif is_nrep:
                result.add(NREP_OUTER_COUNT_WRONG)
            else:
                # Single-repeat level: classify by magnitude of error
                try:
                    diff = abs(int(current) - int(new))
                    result.add(REP_COUNT_OFF_BY_ONE if diff == 1 else REP_COUNT_FAR_OFF)
                except (TypeError, ValueError):
                    result.add(REP_COUNT_FAR_OFF)
            continue

        # ── While / Forever structural errors ─────────────────────────────────
        if tag == MISSING_WHILE:
            result.add(WHILE_MISSING)
            continue
        if tag == UNNECESSARY_WHILE:
            result.add(WHILE_UNNECESSARY)
            continue
        if tag == MISSING_FOREVER:
            result.add(WHILE_MISSING)  # no separate group for Forever
            continue
        if tag == UNNECESSARY_FOREVER:
            result.add(WHILE_UNNECESSARY)
            continue

        # ── Conditional (If / IfElse) structural errors ───────────────────────
        if tag in (MISSING_IF, MISSING_IF_ELSE):
            if _in_while_body(ctx):
                if len(_wif_if_structural) >= 2:
                    result.add(WIF_MULTIPLE_IFS_ERROR)
                else:
                    result.add(WIF_IF_MISSING)
            elif repeat_depth >= 1:
                result.add(IF_MISSING_IN_REPEAT)
                result.add(REP_BODY_IF_MISSING)
            else:
                result.add(IF_MISSING_TOP_LEVEL)
            continue

        if tag in (UNNECESSARY_IF, UNNECESSARY_IF_ELSE):
            if _in_while_body(ctx):
                if len(_wif_if_structural) >= 2:
                    result.add(WIF_MULTIPLE_IFS_ERROR)
                else:
                    result.add(WIF_IF_UNNECESSARY)
            elif repeat_depth >= 1:
                result.add(REP_BODY_IF_UNNECESSARY)
            continue

        # ── Action errors ─────────────────────────────────────────────────────
        if tag not in (MISSING_ACTION, UNNECESSARY_ACTION, WRONG_ACTION):
            continue

        # Dispatch from most specific context to least specific
        if _in_while_if_body(ctx):
            # Inside an If body that is inside a While body (WIF level)
            if tag == MISSING_ACTION:
                result.add(WIF_IF_BODY_ACTION_MISSING)
            elif tag == WRONG_ACTION:
                result.add(WIF_IF_BODY_ACTION_WRONG)
            # UNNECESSARY_ACTION inside WIF If body → treat as WIF extra (no specific tag)

        elif _in_while_body(ctx):
            # Directly inside While body (not nested inside an If)
            if tag == MISSING_ACTION:
                result.add(WHILE_BODY_ACTION_MISSING)
            elif tag == UNNECESSARY_ACTION:
                result.add(WHILE_BODY_ACTION_EXTRA)
            elif tag == WRONG_ACTION:
                result.add(WHILE_BODY_ACTION_WRONG)

        elif _in_if_body(ctx):
            # Inside an If body (at top level or inside Repeat)
            if tag == MISSING_ACTION:
                result.add(IF_BODY_ACTION_MISSING)
            elif tag == WRONG_ACTION:
                result.add(IF_BODY_ACTION_WRONG)

        elif repeat_depth >= 2:
            # Inside the inner Repeat of a nested structure
            if tag == MISSING_ACTION:
                result.add(NREP_INNER_BODY_ACTION_MISSING)
            elif tag == WRONG_ACTION:
                result.add(NREP_INNER_BODY_ACTION_WRONG)

        elif repeat_depth == 1:
            if is_nrep:
                # Action at the outer Repeat level (between inner repeat and outer end)
                if tag == MISSING_ACTION:
                    result.add(NREP_INTER_ACTION_MISSING)
                elif tag == WRONG_ACTION:
                    result.add(NREP_INTER_ACTION_WRONG)
                # UNNECESSARY at inter level — no specific NREP tag, fall to REP body
                elif tag == UNNECESSARY_ACTION:
                    result.add(REP_BODY_ACTION_EXTRA)
            else:
                # Standard single-repeat body action
                if tag == MISSING_ACTION:
                    result.add(REP_BODY_ACTION_MISSING)
                elif tag == UNNECESSARY_ACTION:
                    result.add(REP_BODY_ACTION_EXTRA)
                elif tag == WRONG_ACTION:
                    result.add(REP_BODY_ACTION_WRONG)

        else:
            # Flat / script level
            if has_while_sol:
                # Script-level actions in a While level → after-while sequence
                if tag == MISSING_ACTION:
                    result.add(WHILE_AFTER_SEQ_ACTION_MISSING)
                elif tag == WRONG_ACTION:
                    result.add(WHILE_AFTER_SEQ_ACTION_WRONG)
                elif tag == UNNECESSARY_ACTION:
                    result.add(SEQ_ACTION_UNNECESSARY)
            else:
                if tag == MISSING_ACTION:
                    result.add(SEQ_ACTION_MISSING)
                elif tag == UNNECESSARY_ACTION:
                    result.add(SEQ_ACTION_UNNECESSARY)
                elif tag == WRONG_ACTION:
                    result.add(SEQ_ACTION_WRONG_TYPE)

    # Ensure NREP_COUNTS_INVERTED appears even if no per-error addition fired
    if nrep_inverted:
        result.add(NREP_COUNTS_INVERTED)

    return sorted(result)
