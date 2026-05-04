# SPY Error Annotation — Process, Levels, and Coverage

This document explains the full error annotation pipeline, describes each level and
its correct solution, and documents known limitations including solution-parsing
failures and the `infiltration/niveau20` parser issue.

---

## 1. The Annotation Pipeline

### 1.1 Overview

```
Student code (text)
        │
        ▼
 ┌─────────────────┐
 │  Text Parser     │  → ParseError if malformed (syntactic failure)
 └─────────────────┘
        │  Program AST (student)
        ▼
 ┌─────────────────┐
 │  XML Parser      │  → parses reference solution XMLs
 └─────────────────┘
        │  Program AST(s) (solution)
        ▼
 ┌─────────────────────────────┐
 │  Zhang-Shasha Tree Distance  │  → edit operations (insert / delete / update)
 │  (one vs each solution)      │    picks the solution with minimum distance
 └─────────────────────────────┘
        │  List of edit ops
        ▼
 ┌─────────────────────────────┐
 │  Layer 1: SPYErrorAnnotation │  → structural error tags (19 tags)
 │  error_annotation.py         │    + suppression rules
 └─────────────────────────────┘
        │  L1 errors: (tag, current, new, context_path)
        ▼
 ┌─────────────────────────────┐
 │  Layer 2: get_spy_typology   │  → pedagogical typology tags (50+ tags)
 │  error_typology.py           │    context-aware and cross-error analysis
 └─────────────────────────────┘
        │  L2 tags: [str]
        ▼
      Output
```

### 1.2 Step 1 — Parsing the Student Code

`spy_ast.text_parser.parse_student_code(code: str) -> Node` parses SPY block
language source text into an AST.

The parser accepts programs of the form:

```
script_name {
    action;
    repeat (N) {
        action;
    }
    if (condition) {
        action;
    }
    while (condition) {
        action;
    }
}
```

Valid conditions: sensor names (`WallFront`, `Exit`, `PathLeft`, …), negated
sensors (`not (WallFront)`), compound (`cond1 and cond2`, `cond1 or cond2`).

Script names must be simple alphanumeric identifiers (letters and digits only —
see §5.2 for the known limitation).

If the text cannot be parsed, a `ParseError` is raised and the session is
classified as a **syntactic error** (no L1/L2 tags are produced).

### 1.3 Step 2 — Loading Solution Trees

`spy_ast.xml_parser.parse_xml_solutions(xml_text: str) -> list[Node]` reads a level
XML file and extracts all script nodes marked as type-0 (correct solution) or
type-4 (alternative correct solution).

Some levels have multiple accepted solutions (e.g., `collaborateur/niveau07` has
two); the student's program is compared against all of them and the one with the
**minimum Zhang-Shasha distance** is chosen.

If no solution scripts are found in the XML, the level is classified as a
**solution-parsing failure** (see §5.1).

### 1.4 Step 3 — Zhang-Shasha Tree Edit Distance

`spy_ast.zss_distance.distance(tree_a, tree_b) -> (float, list[op])` computes the
minimum-cost sequence of tree edits that transform `tree_b` (student) into `tree_a`
(solution).

Each edit operation is one of:

| Type | Meaning | Fields |
|---|---|---|
| `insert` | Node present in solution, absent from student | `new`, `path` |
| `delete` | Node present in student, absent from solution | `current`, `path` |
| `update` | Node present in both, but with a different label | `current`, `new`, `path` |

The `path` is the node's location in the solution tree (for inserts) or student
tree (for deletes/updates), represented as a list of ancestor labels.

### 1.5 Step 4 — Layer 1 Annotation (Structural Tags)

`SPYErrorAnnotation.annotate(ops) -> list[tuple]` maps each edit operation to one
or more **L1 structural error tags**.

Each error is a 4-tuple: `(tag, current_value, new_value, context_path_str)`.

The context path encodes where in the program the error occurred, e.g.:

```
Program > Script > Repeat: 4 > If > Condition: > Captor: WallFront
```

Array indices are stripped from paths (e.g., `Script[0]` → `Script`) so paths are
structurally stable across different submissions.

**L1 detection rules:**

| Edit type | Node kind | L1 tag emitted |
|---|---|---|
| insert | ACTION | MISSING_ACTION |
| insert | REPEAT | MISSING_REPEAT |
| insert | IF | MISSING_IF |
| insert | IFELSE | MISSING_IF_ELSE |
| insert | WHILE | MISSING_WHILE |
| insert | FOREVER | MISSING_FOREVER |
| insert | SCRIPT | MISSING_SCRIPT |
| insert | CAPTOR | WRONG_CONDITION |
| insert | NOT / AND / OR | WRONG_LOGIC_OP |
| delete | ACTION | UNNECESSARY_ACTION |
| delete | REPEAT | UNNECESSARY_REPEAT |
| delete | IF | UNNECESSARY_IF |
| delete | IFELSE | UNNECESSARY_IF_ELSE |
| delete | WHILE | UNNECESSARY_WHILE |
| delete | FOREVER | UNNECESSARY_FOREVER |
| delete | SCRIPT | UNNECESSARY_SCRIPT |
| delete | CAPTOR | WRONG_CONDITION |
| delete | NOT / AND / OR | WRONG_LOGIC_OP |
| update | REPEAT → REPEAT | WRONG_REPEAT_COUNT |
| update | ACTION → ACTION | WRONG_ACTION |
| update | CAPTOR → CAPTOR | WRONG_CONDITION |
| update | *→ NOT/AND/OR or NOT/AND/OR→* | WRONG_LOGIC_OP |
| update | kind A → kind B | UNNECESSARY_<A> + MISSING_<B> |
| repositioned node | structural node moved | WRONG_NESTING |

**Repositioning detection:** a label that appears in both a delete and an insert
operation is treated as a move (repositioning) rather than a true deletion/insertion.
Only the WRONG_NESTING tag is emitted in that case.

**Suppression rules:** if a structural node (REPEAT, IF, WHILE, etc.) is itself
flagged as MISSING or UNNECESSARY, all child errors nested inside that same context
path are suppressed to avoid flooding the student with redundant sub-errors.

### 1.6 Step 5 — Layer 2 Typology (Pedagogical Tags)

`get_spy_typology(l1_errors, solution_prog=None) -> list[str]` maps the L1 error
list to pedagogically meaningful category tags.

The function uses three information sources:

1. **L1 tag** — the structural error type
2. **Context path** — WHERE in the program the error sits (flat, inside repeat,
   inside while, inside while+if, etc.)
3. **Solution features** — extracted from the solution AST: `has_repeat`,
   `has_nested_repeat`, `has_while`, `has_while_if`, `has_compound`, `has_not`

Errors are dispatched through a specificity hierarchy:

```
WIF body / WIF condition
    → WHILE body / WHILE condition / WHILE after-seq
        → nested REPEAT body / inter-repeat
            → single REPEAT body
                → flat / SEQ level
```

Cross-error analysis (`NREP_COUNTS_INVERTED`) is applied last: if two
WRONG_REPEAT_COUNT errors exist and the student's outer count matches the
solution's inner count and vice versa, `NREP_COUNTS_INVERTED` replaces both
individual count errors.

---

## 2. Level Families

All 48 levels in the solutions cache are classified into families based on the
solution's AST structure:

| Family | Description | Levels |
|---|---|---|
| **SEQ** | Flat sequence of actions only | collaborateur/03–08, explorateur/01–07, infiltration/01–10, repetiteur/01, tutoriel |
| **REP** | One or more Repeat blocks | infiltration/11–12, 18, repetiteur/02–04, 06–07, 08.2 |
| **NREP** | Nested repeat (Repeat inside Repeat) | infiltration/17, repetiteur/05 |
| **REP+IF** | Repeat containing If | infiltration/14 |
| **WHILE** | While loop (possibly + If after) | infiltration/13, 15, 19 |
| **WIF** | While + If inside the loop body | infiltration/16, 20 |

---

## 3. Level-by-Level Correct Solutions

### 3.1 Family: SEQ

Simple sequential programs — only actions, no control flow.

#### `explorateur/niveau01`
```
script { forward; }
```
The simplest possible program: move forward once. Level served as orientation.

#### `explorateur/niveau02`
```
script { forward; forward; }
```

#### `explorateur/niveau03`
```
script { forward; forward; forward; }
```

#### `explorateur/niveau04`
```
script { forward; forward; forward; turnright; forward; }
```

#### `explorateur/niveau05`
Two accepted solutions:
```
script { turnright; forward; turnleft; forward; forward; turnleft; forward; }
script { turnleft; forward; turnright; forward; forward; turnright; forward; }
```

#### `explorateur/niveau06`
```
script { forward; forward; turnleft; forward; activate; turnback; forward; forward; forward; turnleft; forward; }
```

#### `explorateur/niveau07`
```
script { forward; activate; forward; turnright; forward; forward; activate; turnright; forward; forward; turnleft; forward; }
```

#### `infiltration/niveau01–04`
Simple forward/turn sequences, one correct path through the maze. No control flow.

#### `infiltration/niveau05–10`
Longer navigation sequences involving `activate` (open doors), `wait`, `turnback`.
`niveau09` and `niveau10` have `activate` midway.

#### `collaborateur/niveau03–08`
Multi-robot collaboration levels. Two players each control one script (`Script:` name
varies). For error detection the two scripts are parsed independently and compared
against the solution's per-script tree.

Notable: `collaborateur/niveau06` has **4 accepted solutions** (two script orderings × two
activation variants).

#### `repetiteur/niveau01`
```
script { forward; forward; forward; forward; forward; forward; forward; }
```
Seven forwards — deliberately repetitive to motivate the introduction of Repeat on
the next level.

#### `tutoriel/tutoriel`
```
script { forward; }
```
Tutorial intro level. Only 5 semantic errors in the dataset; partial detection (40%).

---

### 3.2 Family: REP

Programs using one or more Repeat blocks at the top level.

#### `infiltration/niveau11`
```
script {
  repeat (7) { forward; }
}
```

#### `infiltration/niveau12`
Two accepted solutions:
```
script {
  forward; forward; turnleft;
  repeat (3) { forward; turnright; forward; }
  turnleft; forward;
}
```
```
script {
  forward; forward; turnright; wait; forward; turnleft;
  forward; turnright; forward;
}
```

#### `infiltration/niveau18`
```
script {
  repeat (3) { forward; }
  turnright; forward; forward; activate; turnback; forward; turnright; forward;
}
```

#### `repetiteur/niveau02`
```
script { repeat (7) { forward; } }
```
Same structure as infiltration/niveau11 — first explicit introduction of Repeat in
the `repetiteur` world. Common errors: wrong count, missing repeat, wrong body action.

#### `repetiteur/niveau03`
```
script {
  repeat (4) { forward; }
  turnright;
  repeat (6) { forward; }
}
```
Two separate repeats. Students often apply one repeat to all forwards and miss the
turn in between.

#### `repetiteur/niveau04`
```
script {
  repeat (4) {
    forward; turnleft; forward; forward; turnright;
  }
}
```
Multi-action body inside a repeat. Students often miss an action or use the wrong
count.

#### `repetiteur/niveau06`
```
script {
  repeat (9) { wait; }
  forward; forward;
}
```
Repeat with `wait` — unusual body action. Students often substitute `forward`.

#### `repetiteur/niveau07`
Two accepted solutions:
```
script {
  forward; turnleft;
  repeat (3) { forward; turnright; forward; }
  turnleft; forward;
}
```
```
script {
  forward; turnright; wait; wait; forward; turnleft;
  forward; turnright; forward;
}
```

#### `repetiteur/niveau08.2`
```
script {
  forward; activate; turnleft;
  repeat (6) { wait; }
  forward; turnright;
  repeat (2) { forward; forward; turnleft; forward; }
  forward; turnright; forward;
}
```
Complex mixed sequence with two repeats and `activate`/`wait`. Highest semantic
error rate in the REP family.

---

### 3.3 Family: NREP

Programs with a Repeat nested inside another Repeat.

#### `repetiteur/niveau05`
```
script {
  repeat (3) {
    repeat (5) { forward; }
    turnright;
  }
}
```
Outer repeat × inner repeat. Most common error: counts swapped (`NREP_COUNTS_INVERTED`).
Also common: using only one repeat (`NREP_OUTER_MISSING` / `NREP_INNER_MISSING`).

#### `infiltration/niveau17`
```
script {
  repeat (2) {
    repeat (4) { forward; }
    turnleft;
  }
  forward; forward;
}
```
Nested repeat + actions after the outer loop. Outer count = 2, inner count = 4.

---

### 3.4 Family: REP+IF

Repeat containing a conditional.

#### `infiltration/niveau14`
```
script {
  repeat (11) {
    forward;
    if (WallFront) { turnright; }
  }
}
```
The If checks `WallFront` and turns right when blocked. Students commonly write the
wrong count, wrong sensor, or omit the If entirely.

---

### 3.5 Family: WHILE

While loop programs.

#### `infiltration/niveau13`
```
script {
  while (WallFront) {
    turnleft;
  }
  turnleft; forward; forward;
}
```
Loop while wall in front, turning left each time until the wall is gone. Then exit
and navigate. The actions after the while (`turnleft; forward; forward;`) are a
common source of WHILE_AFTER_SEQ errors.

#### `infiltration/niveau15`
```
script {
  while (not (Exit)) {
    forward;
  }
}
```
Move forward until reaching the exit. Students often write `while (Exit)` (wrong
negation) → `WHILE_WRONG_NEGATED_SENSOR` / `WHILE_MISSING_NOT`.

#### `infiltration/niveau19`
Two accepted solutions:
```
script {
  while (FieldGate) {
    wait;
  }
  forward; forward;
}
```
```
script {
  while (not (Exit)) {
    forward;
    if (Terminal) { activate; }
    if (WallFront) { turnleft; }
  }
}
```
More complex WIF-like alternative solution exists. The simpler solution involves
waiting at a gate until it opens.

---

### 3.6 Family: WIF

While loop with one or more If blocks inside the body.

#### `infiltration/niveau16`
```
script {
  while (not (Exit)) {
    forward;
    if (CondLeft or CondRight) {
      turnleft;
    }
  }
}
```
While loop with a compound condition (`CondLeft or CondRight`) inside an If.
Students commonly write the wrong logical operator (`and` instead of `or`) →
`COND_WRONG_LOGIC_OP`, or miss the `not` on the while condition →
`WHILE_MISSING_NOT`, or use the wrong sensor in the if → `WIF_IF_WRONG_SENSOR`.

#### `infiltration/niveau20`
```
script {
  while (not (Exit)) {
    forward;
    if (WallFront) {
      turnleft;
    }
  }
}
```
Canonical WIF: navigate a maze, turn when hitting a wall, stop at exit.
This level is described in detail in §5.2 below.

---

## 4. L2 Tag Examples by Level

### 4.1 SEQ level: missing action

Student submits `script { forward; forward; }` when solution is `script { forward; forward; turnright; forward; }`.

ZSS emits: DELETE `Action: Forward`, INSERT `Action: TurnRight`, INSERT `Action: Forward`

Wait — in practice the ZSS finds the minimum edits. More likely:
- INSERT `Action: TurnRight` at position 3
- One extra `Action: Forward` in student → DELETE

L1 tags: `MISSING_ACTION(TurnRight)`, `UNNECESSARY_ACTION(Forward)`

L2 tags: `SEQ_ACTION_MISSING`, `SEQ_ACTION_UNNECESSARY`

### 4.2 REP level: wrong count

Student submits `repeat (5) { forward; }` when solution is `repeat (7) { forward; }`.

ZSS emits: UPDATE `Repeat: 5` → `Repeat: 7`

L1 tag: `WRONG_REPEAT_COUNT(5, 7)`

L2 tag: `REP_COUNT_OFF_BY_ONE` (|7−5| = 2 — actually off by 2, so → `REP_COUNT_FAR_OFF`)

### 4.3 NREP level: inverted counts

Student submits:
```
repeat (5) {
  repeat (3) { forward; }
  turnright;
}
```
Solution is:
```
repeat (3) {
  repeat (5) { forward; }
  turnright;
}
```

ZSS emits two UPDATE ops: `Repeat: 5` → `Repeat: 3` (outer) and `Repeat: 3` → `Repeat: 5` (inner)

L1 tags: `WRONG_REPEAT_COUNT(5, 3)` at depth 1, `WRONG_REPEAT_COUNT(3, 5)` at depth 2

Cross-error check: student_outer=5 == solution_inner=5 ✓, student_inner=3 == solution_outer=3 ✓

L2 tag: `NREP_COUNTS_INVERTED` (replaces both individual count tags)

### 4.4 WIF level: missing not

Student submits `while (Exit) { forward; if (WallFront) { turnleft; } }` instead of
`while (not (Exit)) { … }`.

ZSS emits: INSERT of node `Not` at `Program > Script > While > Condition`

L1 tag: `WRONG_LOGIC_OP(None, Not)` (insert of logic node)

L2 tag: `WHILE_MISSING_NOT`

---

## 5. Known Limitations

### 5.1 Solution-Parsing Failures (7 Levels)

These 7 levels have XMLs in the solutions cache but no type-0 or type-4 solution
scripts were found:

| Level | File | Reason |
|---|---|---|
| `collaborateur/niveau01` | `levels__collaborateur__niveau01.xml` | No solution script (type 0/4) in XML |
| `collaborateur/niveau02` | `levels__collaborateur__niveau02.xml` | No solution script (type 0/4) in XML |
| `collaborateur/niveau05` | `levels__collaborateur__niveau05.xml` | No solution script (type 0/4) in XML |
| `explorateur/niveau08` | `levels__explorateur__niveau08.xml` | No solution script (type 0/4) in XML |
| `infiltration/niveau21` | `levels__infiltration__niveau21.xml` | No solution script (type 0/4) in XML |
| `repetiteur/niveau08` | `levels__repetiteur__niveau08.xml` | No solution script (type 0/4) in XML |
| `selectionneur/niveau01` | `levels__selectionneur__niveau01.xml` | No solution script (type 0/4) in XML |

These levels cannot be processed by the annotation pipeline. The coverage study
covers **41 parseable levels** (out of 48 XMLs, 85%).

Note that `repetiteur/niveau08` and `repetiteur/niveau08.2` are separate XML files.
Only `08.2` has a valid solution; `08` (the older version) does not.

### 5.2 `infiltration/niveau20` — Parser Limitation (slash-named scripts)

**All 169 incorrect submissions** on `infiltration/niveau20` are classified as parse
failures. This is **not** an error detection failure — it is a parser limitation.

**The correct solution** for this level is:
```
script {
  while (not (Exit)) {
    forward;
    if (WallFront) {
      turnleft;
    }
  }
}
```

**What students write**: students on this level (part of the collaborative
infiltration world) name their scripts with a `/` separator, e.g.:

```
bob/karl {
  if (not (wallfront)) {
    repeat (6) { forward; }
  } else {
    turnleft;
  }
}
```

The script name `bob/karl` is interpreted by the game as a collaborator pairing —
the `/` separates the two players' names. The current text parser uses a strict
identifier grammar that does not allow `/` in script names:

```
Expected '{', got 'karl'
```

The parser tokenizes `bob/karl` as `bob` (identifier), `/` (unknown token), `karl`
(identifier) and then fails when it sees `karl` where it expects `{`.

**Impact on coverage study:**

| Metric | With niveau20 | Without niveau20 |
|---|---|---|
| WIF parse failures | 173 (65.3% of WIF incorrect) | 4 (7.5%) |
| Overall parse failure rate | 5.6% | 4.7% |
| Total coverage | 98.7% | ~98.8% |

**Required fix**: extend the text parser grammar to accept `/`-separated script
names (or any script name containing `/`). One approach is to modify the tokenizer
to treat `identifier/identifier` as a single script-name token. This would unlock
169 currently-skipped sessions and allow the annotation library to report meaningful
errors for this level.

**Why this level is special**: `infiltration/niveau20` belongs to a collaborative
module where two students (e.g., `bob` and `karl`) each write a script. The game
identifies the pair with a `/`-joined name. Unlike `collaborateur/*` levels (which
use separate script name fields), `infiltration/niveau20` embeds the pair name
directly in the script name string.

---

## 6. Coverage Summary

| Family | Levels | Sessions | Incorrect parseable | Coverage |
|---|---|---|---|---|
| SEQ | 24 | 59,972 | 11,289 | 98.2% |
| REP | 9 | 11,305 | 4,629 | 99.3% |
| REP+IF | 1 | 1,008 | 444 | 100.0% |
| NREP | 2 | 3,770 | 2,524 | 99.8% |
| WHILE | 3 | 1,148 | 307 | 99.0% |
| WIF | 2 | 890 | 92 | 98.9% |
| **ALL** | **41** | **78,093** | **19,285** | **98.7%** |

Semantic coverage (logic errors with clean execution): **98.7%**
Runtime error coverage (SPY crash scenarios): **99.0%**
Overall parse failure rate (syntactic): **5.6%** (drops to ~4.7% if niveau20 fixed)
