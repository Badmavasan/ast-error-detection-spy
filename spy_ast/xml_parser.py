"""
xml_parser.py
=============
Parse an SPY level XML file into SPY AST nodes for the solution scripts.

Only scripts with type="4" (Hidden solution) are used as reference answers.
Type 0 (Optimal) is also accepted as a valid solution — this mirrors the
author's guidance that solutions were added in v2.

XML → AST mapping
─────────────────
<action type="Forward"/>           →  Node("Action: Forward")
<for nbFor="4">...</for>           →  Node("Repeat: 4", children=body)
<if><condition>...<container>...   →  Node("If",      [Condition:, Container:])
<ifElse>...                        →  Node("IfElse",  [Condition:, ThenContainer:, ElseContainer:])
<while><condition>...<container>.. →  Node("While",   [Condition:, Container:])
<forever>...</forever>             →  Node("Forever", children=body)
<captor type="WallFront"/>         →  Node("Captor: WallFront")
<and><conditionLeft>...<conditionRight>..  →  Node("And", [CondLeft:, CondRight:])
<or>  …same…                       →  Node("Or",  [CondLeft:, CondRight:])
<not><captor …/>                   →  Node("Not", [inner])
"""

from xml.etree import ElementTree as ET
from .node import Node
from .constants import (
    LABEL_PROGRAM, LABEL_SCRIPT,
    action_label, repeat_label, captor_label,
    LABEL_IF, LABEL_IF_ELSE, LABEL_WHILE, LABEL_FOREVER,
    LABEL_CONDITION, LABEL_CONTAINER, LABEL_THEN, LABEL_ELSE,
    LABEL_COND_LEFT, LABEL_COND_RIGHT,
    LABEL_AND, LABEL_OR, LABEL_NOT,
)

# Script type values treated as valid solutions
_SOLUTION_TYPES = {"0", "4"}   # 0=Optimal, 4=Hidden


def parse_xml_solutions(xml_text: str) -> list[Node]:
    """
    Parse an SPY level XML file and return one Program node per solution script.

    A level may define several <script> tags; typically one is the hidden
    solution (type="4"), others may be guard scripts (type="3") or bugged
    demonstrations. We extract only solution-typed scripts.

    Parameters
    ----------
    xml_text : str
        Raw XML content of the level file.

    Returns
    -------
    list[Node]
        One Program node per solution script found.  Each Program has exactly
        one Script child carrying the solution body.  Returns [] if no solution
        script is found.
    """
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML: {exc}") from exc

    results = []
    for script_el in root.findall("script"):
        stype = script_el.get("type", "3")
        if stype not in _SOLUTION_TYPES:
            continue
        body_nodes = _parse_body(script_el)
        script_node = Node(LABEL_SCRIPT, children=body_nodes)
        results.append(Node(LABEL_PROGRAM, children=[script_node]))

    return results


# ── Recursive XML-to-AST helpers ──────────────────────────────────────────────

def _parse_body(container_el) -> list[Node]:
    """Parse child XML elements of a script/for/container/forever as statements."""
    nodes = []
    for child in container_el:
        node = _parse_stmt(child)
        if node is not None:
            nodes.append(node)
    return nodes


def _parse_stmt(el) -> Node | None:
    tag = el.tag.lower()

    if tag == "action":
        atype = el.get("type", "")
        return Node(action_label(atype))

    if tag == "for":
        nb = int(el.get("nbFor", 1))
        body = _parse_body(el)
        return Node(repeat_label(nb), children=body)

    if tag == "if":
        cond_el = el.find("condition")
        cont_el = el.find("container")
        cond_node   = _parse_condition_wrapper(cond_el)
        cont_node   = Node(LABEL_CONTAINER, children=_parse_body(cont_el) if cont_el is not None else [])
        return Node(LABEL_IF, children=[cond_node, cont_node])

    if tag == "ifelse":
        cond_el  = el.find("condition")
        then_el  = el.find("thenContainer")
        else_el  = el.find("elseContainer")
        cond_node = _parse_condition_wrapper(cond_el)
        then_node = Node(LABEL_THEN, children=_parse_body(then_el) if then_el is not None else [])
        else_node = Node(LABEL_ELSE, children=_parse_body(else_el) if else_el is not None else [])
        return Node(LABEL_IF_ELSE, children=[cond_node, then_node, else_node])

    if tag == "while":
        cond_el = el.find("condition")
        cont_el = el.find("container")
        cond_node = _parse_condition_wrapper(cond_el)
        cont_node = Node(LABEL_CONTAINER, children=_parse_body(cont_el) if cont_el is not None else [])
        return Node(LABEL_WHILE, children=[cond_node, cont_node])

    if tag == "forever":
        body = _parse_body(el)
        return Node(LABEL_FOREVER, children=body)

    return None


def _parse_condition_wrapper(cond_el) -> Node:
    """Wrap a <condition>/<thenCondition>/<elseCondition> element into a Condition: node."""
    if cond_el is None:
        return Node(LABEL_CONDITION)
    children = []
    for child in cond_el:
        node = _parse_condition_expr(child)
        if node:
            children.append(node)
    return Node(LABEL_CONDITION, children=children)


def _parse_condition_expr(el) -> Node | None:
    tag = el.tag.lower()

    if tag == "captor":
        ctype = el.get("type", "Unknown")
        return Node(captor_label(ctype))

    if tag in ("and", "or"):
        label = LABEL_AND if tag == "and" else LABEL_OR
        left_el  = el.find("conditionLeft")
        right_el = el.find("conditionRight")
        left_children  = [_parse_condition_expr(c) for c in left_el]  if left_el  is not None else []
        right_children = [_parse_condition_expr(c) for c in right_el] if right_el is not None else []
        left_children  = [n for n in left_children  if n]
        right_children = [n for n in right_children if n]
        left_node  = Node(LABEL_COND_LEFT,  children=left_children)
        right_node = Node(LABEL_COND_RIGHT, children=right_children)
        return Node(label, children=[left_node, right_node])

    if tag == "not":
        inner_children = [_parse_condition_expr(c) for c in el]
        inner_children = [n for n in inner_children if n]
        return Node(LABEL_NOT, children=inner_children)

    return None
