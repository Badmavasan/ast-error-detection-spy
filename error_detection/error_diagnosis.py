"""
error_diagnosis.py
==================
Public entry points for SPY error detection.

The comparison strategy mirrors the algopython library:

1.  Parse the student code text into a SPY AST (Program node).
2.  Parse each reference solution XML into SPY AST(s).
3.  For multi-script programs, match student scripts to solution scripts
    by index (positional pairing); unmatched scripts are excess/missing.
4.  Compute Zhang-Shasha tree edit distance between each student script
    and its paired solution script.
5.  Pick the solution with minimum total edit distance.
6.  Translate edit operations into SPY error tags via SPYErrorAnnotation.

Main functions
──────────────
get_spy_errors(student_code, solution_xml_texts)
    → (distance: float, errors: list[tuple])

get_spy_errors_from_nodes(student_program, solution_programs)
    → (distance: float, errors: list[tuple])
"""

from __future__ import annotations

from .error_annotation import SPYErrorAnnotation
from .error_typology import get_spy_typology
from spy_ast.node import Node
from spy_ast.text_parser import parse_student_code, ParseError
from spy_ast.xml_parser import parse_xml_solutions
from spy_ast.zss_distance import distance as zss_distance
from spy_ast.constants import LABEL_SCRIPT


# ── Script-level comparison ────────────────────────────────────────────────────

def _compare_programs(
    student_prog: Node,
    solution_prog: Node,
) -> tuple[float, list]:
    """
    Compare two Program nodes script-by-script (positional pairing).

    Returns (total_distance, all_l1_errors).
    """
    student_scripts  = student_prog.children
    solution_scripts = solution_prog.children

    annotator  = SPYErrorAnnotation()
    total_dist = 0.0
    all_errors: list = []

    n_pairs = max(len(student_scripts), len(solution_scripts))
    for i in range(n_pairs):
        if i < len(student_scripts) and i < len(solution_scripts):
            s_script = student_scripts[i]
            r_script = solution_scripts[i]
        elif i >= len(student_scripts):
            r_script = solution_scripts[i]
            s_script = Node(LABEL_SCRIPT)
        else:
            s_script = student_scripts[i]
            r_script = Node(LABEL_SCRIPT)

        dist, ops = zss_distance(s_script, r_script, get_children=Node.get_children)
        total_dist += dist
        all_errors.extend(annotator.annotate(ops))

    return total_dist, all_errors


# ── Public API ─────────────────────────────────────────────────────────────────

def get_spy_errors_from_nodes(
    student_program: Node,
    solution_programs: list[Node],
) -> tuple[float, list]:
    """
    Compare a parsed student Program node against a list of parsed solution
    Program nodes.  Returns the result for the closest solution.

    Parameters
    ----------
    student_program  : Node   root of the student's Program tree
    solution_programs: list   list of Program nodes (one per solution script)

    Returns
    -------
    (distance, errors)
        distance – Zhang-Shasha edit distance to the best-matching solution
        errors   – list of (tag, current, new, context) tuples
    """
    if not solution_programs:
        return 0.0, []

    best = None
    for sol in solution_programs:
        dist, errors = _compare_programs(student_program, sol)
        if best is None or dist < best[0]:
            best = (dist, errors)

    return best


def get_spy_errors_with_typology(
    student_code: str,
    solution_xml_texts: list[str],
) -> tuple[float, list, list]:
    """
    Full two-layer analysis: distance + L1 structural errors + L2 typology tags.

    Parameters
    ----------
    student_code       : str   raw student program text
    solution_xml_texts : list  raw XML content of level files

    Returns
    -------
    (distance, l1_errors, l2_tags)
        distance  – tree edit distance to the best-matching solution
        l1_errors – list of (tag, current, new, context) structural errors
        l2_tags   – sorted list of unique L2 pedagogical typology tag strings
    """
    if not student_code or not student_code.strip():
        return 0.0, [], []

    try:
        student_prog = parse_student_code(student_code)
    except ParseError:
        return float("inf"), [], []

    solution_programs: list[Node] = []
    for xml_text in solution_xml_texts:
        try:
            solution_programs.extend(parse_xml_solutions(xml_text))
        except ValueError:
            continue

    if not solution_programs:
        return 0.0, [], []

    best_dist = None
    best_errors = None
    best_sol = None

    for sol in solution_programs:
        dist, errors = _compare_programs(student_prog, sol)
        if best_dist is None or dist < best_dist:
            best_dist   = dist
            best_errors = errors
            best_sol    = sol

    # Layer 2 — pass the first script of the best solution for structure analysis
    sol_script = best_sol.children[0] if best_sol and best_sol.children else None
    l2_tags = get_spy_typology(best_errors, solution_prog=sol_script)

    return best_dist, best_errors, l2_tags


def get_spy_errors(
    student_code: str,
    solution_xml_texts: list[str],
) -> tuple[float, list]:
    """
    Parse raw strings and detect errors.

    Parameters
    ----------
    student_code       : str   raw ObjectContent from an 'executed' LRS event
    solution_xml_texts : list  raw XML content of level files (one or more)

    Returns
    -------
    (distance, errors)
        distance – tree edit distance to the best-matching solution
        errors   – list of (tag, current, new, context) tuples
                   Empty list when student code is empty or no solution exists.
    """
    if not student_code or not student_code.strip():
        return 0.0, []

    try:
        student_prog = parse_student_code(student_code)
    except ParseError:
        return float("inf"), []

    solution_programs: list[Node] = []
    for xml_text in solution_xml_texts:
        try:
            solution_programs.extend(parse_xml_solutions(xml_text))
        except ValueError:
            continue

    if not solution_programs:
        return 0.0, []

    return get_spy_errors_from_nodes(student_prog, solution_programs)
