"""
Quick smoke-test for the native SPY AST error detection pipeline.
Run from the spy-error-annotation/ directory:

    python test_pipeline.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from spy_ast.text_parser import parse_student_code
from spy_ast.xml_parser import parse_xml_solutions
from spy_ast.node import Node
from error_detection.error_diagnosis import get_spy_errors, get_spy_errors_from_nodes, get_spy_errors_with_typology

# ── Helpers ────────────────────────────────────────────────────────────────────

def _print_tree(node: Node, indent: int = 0):
    print("  " * indent + node.label)
    for c in node.children:
        _print_tree(c, indent + 1)


def _hr(title: str):
    print(f"\n{'─'*60}")
    print(f"  {title}")
    print('─'*60)


# ── Test 1: parser smoke-tests ─────────────────────────────────────────────────

_HR = "─" * 60

_samples = [
    # (description, text)
    ("simple action",
     "plok { forward; }"),

    ("repeat + if",
     "erty { repeat (4) { forward; if (pathleft) { turnleft; } } }"),

    ("nested repeats",
     "erty { repeat (3) { repeat (3) { forward; turnright; } } }"),

    ("while with not",
     "els { while (not (fieldgate)) { forward; if (wallfront) { turnleft; } } }"),

    ("compound or condition",
     "erty { while (not (exit)) { if ((wallfront) or (fieldgate)) { turnleft; } forward; } }"),

    ("multi-script",
     "plok { if (not (fieldgate)) { forward; } forward; }\n"
     "erty { forward; forward; forward; activate; forward; }"),
]


def test_text_parser():
    _hr("TEXT PARSER")
    for desc, text in _samples:
        print(f"\n[{desc}]")
        print(f"  Input: {text!r}")
        try:
            tree = parse_student_code(text)
            _print_tree(tree, indent=2)
            print("  ✓ parsed OK")
        except Exception as exc:
            print(f"  ✗ FAILED: {exc}")


# ── Test 2: minimal XML round-trip ─────────────────────────────────────────────

_MINIMAL_XML = """<?xml version="1.0"?>
<level>
  <script outputLine="Azerty" type="4">
    <for nbFor="4">
      <action type="Forward"/>
      <if>
        <condition>
          <captor type="PathLeft"/>
        </condition>
        <container>
          <action type="TurnLeft"/>
        </container>
      </if>
    </for>
  </script>
</level>"""

_SOLUTION_TEXT = "azerty { repeat (4) { forward; if (pathleft) { turnleft; } } }"


def test_xml_parser():
    _hr("XML PARSER")
    print("  Input XML: (see _MINIMAL_XML constant)")
    sols = parse_xml_solutions(_MINIMAL_XML)
    print(f"  Solution programs found: {len(sols)}")
    for i, prog in enumerate(sols):
        print(f"\n  Solution {i+1}:")
        _print_tree(prog, indent=4)


# ── Test 3: error detection – correct solution ─────────────────────────────────

def test_correct_solution():
    _hr("ERROR DETECTION – correct submission")
    dist, errors = get_spy_errors(_SOLUTION_TEXT, [_MINIMAL_XML])
    print(f"  Code:     {_SOLUTION_TEXT!r}")
    print(f"  Distance: {dist}")
    print(f"  Errors:   {errors}")
    assert dist == 0, f"Expected distance 0, got {dist}"
    assert errors == [], f"Expected no errors, got {errors}"
    print("  ✓ PASS")


# ── Test 4: wrong repeat count ─────────────────────────────────────────────────

def test_wrong_repeat_count():
    _hr("ERROR DETECTION – wrong repeat count (16 instead of 4)")
    wrong_code = "erty { repeat (16) { forward; if (pathleft) { turnleft; } } }"
    dist, errors = get_spy_errors(wrong_code, [_MINIMAL_XML])
    print(f"  Code:     {wrong_code!r}")
    print(f"  Distance: {dist}")
    print(f"  Errors:")
    for e in errors:
        print(f"    {e}")
    tags = [e[0] for e in errors]
    assert "WRONG_REPEAT_COUNT" in tags, f"Expected WRONG_REPEAT_COUNT, got {tags}"
    print("  ✓ PASS")


# ── Test 5: missing if ─────────────────────────────────────────────────────────

def test_missing_if():
    _hr("ERROR DETECTION – missing if statement")
    code = "erty { repeat (4) { forward; } }"
    dist, errors = get_spy_errors(code, [_MINIMAL_XML])
    print(f"  Code:     {code!r}")
    print(f"  Distance: {dist}")
    print(f"  Errors:")
    for e in errors:
        print(f"    {e}")
    tags = [e[0] for e in errors]
    assert "MISSING_IF" in tags, f"Expected MISSING_IF, got {tags}"
    print("  ✓ PASS")


# ── Test 6: unnecessary action ─────────────────────────────────────────────────

def test_unnecessary_action():
    _hr("ERROR DETECTION – extra unnecessary action")
    code = "erty { repeat (4) { forward; turnright; if (pathleft) { turnleft; } } }"
    dist, errors = get_spy_errors(code, [_MINIMAL_XML])
    print(f"  Code:     {code!r}")
    print(f"  Distance: {dist}")
    print(f"  Errors:")
    for e in errors:
        print(f"    {e}")
    tags = [e[0] for e in errors]
    assert "UNNECESSARY_ACTION" in tags, f"Expected UNNECESSARY_ACTION, got {tags}"
    print("  ✓ PASS")


# ── Test 7: wrong condition ────────────────────────────────────────────────────

def test_wrong_condition():
    _hr("ERROR DETECTION – wrong condition (wallfront instead of pathleft)")
    code = "erty { repeat (4) { forward; if (wallfront) { turnleft; } } }"
    dist, errors = get_spy_errors(code, [_MINIMAL_XML])
    print(f"  Code:     {code!r}")
    print(f"  Distance: {dist}")
    print(f"  Errors:")
    for e in errors:
        print(f"    {e}")
    tags = [e[0] for e in errors]
    assert "WRONG_CONDITION" in tags, f"Expected WRONG_CONDITION, got {tags}"
    print("  ✓ PASS")


# ── Test 8: real student trajectory from dataset ───────────────────────────────

def test_real_student():
    _hr("REAL STUDENT DATA (student 100F3EFE on niveau06)")
    submissions = [
        "erty { repeat (4) { forward; if (pathleft) { turnleft; } } }",   # attempt 1 – wrong count
        "erty { repeat (16) { forward; if (pathleft) { turnleft; } } }",  # attempt 2 – succeeds
    ]
    for i, code in enumerate(submissions, 1):
        dist, errors = get_spy_errors(code, [_MINIMAL_XML])
        tags = [e[0] for e in errors]
        print(f"\n  Attempt {i}: {code!r}")
        print(f"    dist={dist}  tags={tags}")


# ── Layer-2 typology tests ─────────────────────────────────────────────────────

# SEQ level – explorateur niveau01 style
_SEQ_XML = """<?xml version="1.0"?><level>
  <script outputLine="Azerty" type="4">
    <action type="Forward"/>
    <action type="Forward"/>
    <action type="TurnRight"/>
  </script>
</level>"""

# Simple Repeat – infiltration niveau11 style
_REP_XML = """<?xml version="1.0"?><level>
  <script outputLine="Azerty" type="4">
    <for nbFor="7">
      <action type="Forward"/>
    </for>
  </script>
</level>"""

# Nested Repeat – repetiteur niveau05 style
_NREP_XML = """<?xml version="1.0"?><level>
  <script outputLine="Azerty" type="4">
    <for nbFor="3">
      <for nbFor="5">
        <action type="Forward"/>
      </for>
      <action type="TurnRight"/>
    </for>
  </script>
</level>"""

# While level – infiltration niveau15 style
_WHILE_XML = """<?xml version="1.0"?><level>
  <script outputLine="Azerty" type="4">
    <while>
      <condition><not><captor type="Exit"/></not></condition>
      <container><action type="Forward"/></container>
    </while>
  </script>
</level>"""

# While + If – infiltration niveau20 style
_WIF_XML = """<?xml version="1.0"?><level>
  <script outputLine="Azerty" type="4">
    <while>
      <condition><not><captor type="Exit"/></not></condition>
      <container>
        <action type="Forward"/>
        <if>
          <condition><captor type="WallFront"/></condition>
          <container><action type="TurnLeft"/></container>
        </if>
      </container>
    </while>
  </script>
</level>"""

# While + compound Or condition – infiltration niveau16 style
_WIF_OR_XML = """<?xml version="1.0"?><level>
  <script outputLine="Azerty" type="4">
    <while>
      <condition><not><captor type="Exit"/></not></condition>
      <container>
        <action type="Forward"/>
        <if>
          <condition>
            <or>
              <conditionLeft><captor type="WallFront"/></conditionLeft>
              <conditionRight><captor type="FieldGate"/></conditionRight>
            </or>
          </condition>
          <container><action type="TurnLeft"/></container>
        </if>
      </container>
    </while>
  </script>
</level>"""


def _typology(student_code, xml):
    dist, l1, l2 = get_spy_errors_with_typology(student_code, [xml])
    return dist, l1, l2


def test_typology_seq_missing_action():
    _hr("TYPOLOGY – SEQ: missing action in flat sequence")
    code = "azerty { forward; }"
    dist, l1, l2 = _typology(code, _SEQ_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "SEQ_ACTION_MISSING" in l2, f"Expected SEQ_ACTION_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_seq_wrong_type():
    _hr("TYPOLOGY – SEQ: wrong action type in flat sequence")
    code = "azerty { forward; forward; turnleft; }"  # turnleft vs turnright
    dist, l1, l2 = _typology(code, _SEQ_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "SEQ_ACTION_WRONG_TYPE" in l2, f"Expected SEQ_ACTION_WRONG_TYPE, got {l2}"
    print("  ✓ PASS")


def test_typology_rep_missing():
    _hr("TYPOLOGY – REP: no repeat at all")
    code = "azerty { forward; forward; forward; forward; forward; forward; forward; }"
    dist, l1, l2 = _typology(code, _REP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "REP_MISSING" in l2, f"Expected REP_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_rep_count_off_by_one():
    _hr("TYPOLOGY – REP: repeat count off by one (6 instead of 7)")
    code = "azerty { repeat (6) { forward; } }"
    dist, l1, l2 = _typology(code, _REP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "REP_COUNT_OFF_BY_ONE" in l2, f"Expected REP_COUNT_OFF_BY_ONE, got {l2}"
    print("  ✓ PASS")


def test_typology_rep_count_far_off():
    _hr("TYPOLOGY – REP: repeat count far off (3 instead of 7)")
    code = "azerty { repeat (3) { forward; } }"
    dist, l1, l2 = _typology(code, _REP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "REP_COUNT_FAR_OFF" in l2, f"Expected REP_COUNT_FAR_OFF, got {l2}"
    print("  ✓ PASS")


def test_typology_rep_body_action_wrong():
    _hr("TYPOLOGY – REP: wrong action inside repeat body")
    code = "azerty { repeat (7) { turnleft; } }"  # turnleft instead of forward
    dist, l1, l2 = _typology(code, _REP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "REP_BODY_ACTION_WRONG" in l2, f"Expected REP_BODY_ACTION_WRONG, got {l2}"
    print("  ✓ PASS")


def test_typology_nrep_outer_missing():
    _hr("TYPOLOGY – NREP: outer repeat missing")
    # Student writes no repeat where solution needs nested repeat
    code = "azerty { forward; forward; }"
    dist, l1, l2 = _typology(code, _NREP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "NREP_OUTER_MISSING" in l2 or "REP_MISSING" in l2, \
        f"Expected NREP_OUTER_MISSING or REP_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_nrep_inner_missing():
    _hr("TYPOLOGY – NREP: inner repeat missing (student has only outer)")
    code = "azerty { repeat (3) { forward; turnright; } }"
    dist, l1, l2 = _typology(code, _NREP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "NREP_INNER_MISSING" in l2, f"Expected NREP_INNER_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_nrep_inner_count_wrong():
    _hr("TYPOLOGY – NREP: inner count wrong (4 instead of 5)")
    code = "azerty { repeat (3) { repeat (4) { forward; } turnright; } }"
    dist, l1, l2 = _typology(code, _NREP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "NREP_INNER_COUNT_WRONG" in l2, f"Expected NREP_INNER_COUNT_WRONG, got {l2}"
    print("  ✓ PASS")


def test_typology_nrep_counts_inverted():
    _hr("TYPOLOGY – NREP: counts inverted (student swapped 3 and 5)")
    code = "azerty { repeat (5) { repeat (3) { forward; } turnright; } }"
    dist, l1, l2 = _typology(code, _NREP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "NREP_COUNTS_INVERTED" in l2, f"Expected NREP_COUNTS_INVERTED, got {l2}"
    print("  ✓ PASS")


def test_typology_nrep_inter_action_missing():
    _hr("TYPOLOGY – NREP: inter-repeat action missing (TurnRight between inner & outer)")
    code = "azerty { repeat (3) { repeat (5) { forward; } } }"  # missing TurnRight at outer level
    dist, l1, l2 = _typology(code, _NREP_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "NREP_INTER_ACTION_MISSING" in l2, f"Expected NREP_INTER_ACTION_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_rep_body_if_missing():
    _hr("TYPOLOGY – REP+IF: if block missing inside repeat body")
    code = "erty { repeat (4) { forward; } }"
    dist, l1, l2 = _typology(code, _MINIMAL_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "REP_BODY_IF_MISSING" in l2, f"Expected REP_BODY_IF_MISSING, got {l2}"
    assert "IF_MISSING_IN_REPEAT" in l2, f"Expected IF_MISSING_IN_REPEAT, got {l2}"
    print("  ✓ PASS")


def test_typology_if_wrong_sensor():
    _hr("TYPOLOGY – REP+IF: wrong sensor in if condition")
    code = "erty { repeat (4) { forward; if (wallfront) { turnleft; } } }"
    dist, l1, l2 = _typology(code, _MINIMAL_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "IF_WRONG_SENSOR" in l2, f"Expected IF_WRONG_SENSOR, got {l2}"
    print("  ✓ PASS")


def test_typology_while_missing():
    _hr("TYPOLOGY – WHILE: while loop missing entirely")
    code = "azerty { forward; forward; forward; }"
    dist, l1, l2 = _typology(code, _WHILE_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "WHILE_MISSING" in l2, f"Expected WHILE_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_while_missing_not():
    _hr("TYPOLOGY – WHILE: student omitted 'not' in while condition")
    code = "azerty { while (exit) { forward; } }"
    dist, l1, l2 = _typology(code, _WHILE_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "WHILE_MISSING_NOT" in l2, f"Expected WHILE_MISSING_NOT, got {l2}"
    print("  ✓ PASS")


def test_typology_while_wrong_sensor():
    _hr("TYPOLOGY – WHILE: wrong sensor in while condition (no 'not')")
    # Solution: while (not(exit)), student writes: while (not(fieldgate))
    code = "azerty { while (not (fieldgate)) { forward; } }"
    dist, l1, l2 = _typology(code, _WHILE_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "WHILE_WRONG_NEGATED_SENSOR" in l2, f"Expected WHILE_WRONG_NEGATED_SENSOR, got {l2}"
    print("  ✓ PASS")


def test_typology_while_body_action_missing():
    _hr("TYPOLOGY – WHILE: action missing in while body")
    code = "azerty { while (not (exit)) { } }"
    dist, l1, l2 = _typology(code, _WHILE_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "WHILE_BODY_ACTION_MISSING" in l2, f"Expected WHILE_BODY_ACTION_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_wif_if_missing():
    _hr("TYPOLOGY – WIF: if missing inside while body")
    code = "azerty { while (not (exit)) { forward; } }"
    dist, l1, l2 = _typology(code, _WIF_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "WIF_IF_MISSING" in l2, f"Expected WIF_IF_MISSING, got {l2}"
    print("  ✓ PASS")


def test_typology_wif_wrong_sensor():
    _hr("TYPOLOGY – WIF: wrong sensor in if inside while")
    code = "azerty { while (not (exit)) { forward; if (pathleft) { turnleft; } } }"
    dist, l1, l2 = _typology(code, _WIF_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "WIF_IF_WRONG_SENSOR" in l2, f"Expected WIF_IF_WRONG_SENSOR, got {l2}"
    print("  ✓ PASS")


def test_typology_cond_missing_compound():
    _hr("TYPOLOGY – COND: student uses simple captor where solution needs or(...)")
    # Solution: if(or(wallfront, fieldgate)), student writes if(wallfront)
    code = "azerty { while (not (exit)) { forward; if (wallfront) { turnleft; } } }"
    dist, l1, l2 = _typology(code, _WIF_OR_XML)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "COND_MISSING_COMPOUND" in l2, f"Expected COND_MISSING_COMPOUND, got {l2}"
    print("  ✓ PASS")


def test_typology_cond_wrong_sensor_left():
    _hr("TYPOLOGY – COND: wrong sensor in left operand of or(...)")
    # Solution: or(wallfront, fieldgate), student writes or(pathleft, fieldgate)
    _wif_or_pathleft = """<?xml version="1.0"?><level>
  <script outputLine="Azerty" type="4">
    <while>
      <condition><not><captor type="Exit"/></not></condition>
      <container>
        <action type="Forward"/>
        <if>
          <condition>
            <or>
              <conditionLeft><captor type="WallFront"/></conditionLeft>
              <conditionRight><captor type="FieldGate"/></conditionRight>
            </or>
          </condition>
          <container><action type="TurnLeft"/></container>
        </if>
      </container>
    </while>
  </script>
</level>"""
    code = "azerty { while (not (exit)) { forward; if ((pathleft) or (fieldgate)) { turnleft; } } }"
    dist, l1, l2 = _typology(code, _wif_or_pathleft)
    print(f"  L1: {[e[0] for e in l1]}")
    print(f"  L2: {l2}")
    assert "COND_WRONG_SENSOR_LEFT" in l2, f"Expected COND_WRONG_SENSOR_LEFT, got {l2}"
    print("  ✓ PASS")


# ── Runner ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_text_parser()
    test_xml_parser()
    test_correct_solution()
    test_wrong_repeat_count()
    test_missing_if()
    test_unnecessary_action()
    test_wrong_condition()
    test_real_student()

    # Layer 2 typology tests
    test_typology_seq_missing_action()
    test_typology_seq_wrong_type()
    test_typology_rep_missing()
    test_typology_rep_count_off_by_one()
    test_typology_rep_count_far_off()
    test_typology_rep_body_action_wrong()
    test_typology_nrep_outer_missing()
    test_typology_nrep_inner_missing()
    test_typology_nrep_inner_count_wrong()
    test_typology_nrep_counts_inverted()
    test_typology_nrep_inter_action_missing()
    test_typology_rep_body_if_missing()
    test_typology_if_wrong_sensor()
    test_typology_while_missing()
    test_typology_while_missing_not()
    test_typology_while_wrong_sensor()
    test_typology_while_body_action_missing()
    test_typology_wif_if_missing()
    test_typology_wif_wrong_sensor()
    test_typology_cond_missing_compound()
    test_typology_cond_wrong_sensor_left()

    print("\n✓ All tests passed.\n")
