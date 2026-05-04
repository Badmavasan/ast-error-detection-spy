# SPY Error Annotation — Error Taxonomy, Families, and Detection Rules

---

## Overview: Two-Layer Architecture

| Layer | Module | What it answers |
|---|---|---|
| **L1 — Structural** | `error_detection/error_annotation.py` | *What node is structurally different?* (insert / delete / update from Zhang-Shasha) |
| **L2 — Typology** | `error_detection/error_typology.py` | *What kind of pedagogical mistake is this?* (L1 tag + context path → level family) |

**Entry points:**

```python
# L1 only
dist, l1_errors = get_spy_errors(student_code, xml_texts)

# L1 + L2
dist, l1_errors, l2_tags = get_spy_errors_with_typology(student_code, xml_texts)
```

---

## Layer 1 — Structural Error Tags

Each L1 error is a 4-tuple: `(tag, current, new, context)`

| Error Tag | Family | `current` | `new` | Detection Rule |
|---|---|---|---|---|
| `MISSING_ACTION` | Action | `None` | action type (e.g. `"Forward"`) | ZSS **insert** on `Action: X`; label not in any delete (not a reposition) |
| `UNNECESSARY_ACTION` | Action | action type | `None` | ZSS **delete** on `Action: X`; label not in any insert |
| `WRONG_ACTION` | Action | student action type | solution action type | ZSS **update** where both current and new have kind `ACTION` |
| `MISSING_REPEAT` | Repeat | `None` | count N (e.g. `"4"`) | ZSS **insert** on `Repeat: N`; label not in any delete |
| `UNNECESSARY_REPEAT` | Repeat | count N | `None` | ZSS **delete** on `Repeat: N`; label not in any insert |
| `WRONG_REPEAT_COUNT` | Repeat | student N | solution N | ZSS **update** where both labels have kind `REPEAT` but different values |
| `MISSING_IF` | Conditional | `None` | `None` | ZSS **insert** on `If` node; label not in any delete |
| `UNNECESSARY_IF` | Conditional | `None` | `None` | ZSS **delete** on `If` node; label not in any insert |
| `MISSING_IF_ELSE` | Conditional | `None` | `None` | ZSS **insert** on `IfElse` node |
| `UNNECESSARY_IF_ELSE` | Conditional | `None` | `None` | ZSS **delete** on `IfElse` node |
| `MISSING_WHILE` | Loop | `None` | `None` | ZSS **insert** on `While` node; label not in any delete |
| `UNNECESSARY_WHILE` | Loop | `None` | `None` | ZSS **delete** on `While` node; label not in any insert |
| `MISSING_FOREVER` | Loop | `None` | `None` | ZSS **insert** on `Forever` node |
| `UNNECESSARY_FOREVER` | Loop | `None` | `None` | ZSS **delete** on `Forever` node |
| `WRONG_CONDITION` | Condition | student captor or `None` | solution captor or `None` | ZSS **update** on two `Captor: X` nodes; or **insert**/**delete** of a `Captor: X` that is the sole node differing in a condition subtree |
| `WRONG_LOGIC_OP` | Condition | current label or `None` | new label or `None` | ZSS **update** where one or both labels have kind `AND`, `OR`, or `NOT`; or **insert**/**delete** of `Not`, `And`, `Or` |
| `WRONG_NESTING` | Structural | node label | `None` | Same label appears in both a **delete** and an **insert** operation (repositioning); only checked for `ACTION`, `REPEAT`, `IF`, `IFELSE`, `WHILE`, `FOREVER` |
| `MISSING_SCRIPT` | Multi-script | `None` | `None` | Solution has more scripts than student; ZSS compares solution script to empty `Script` node → **insert** on `Script` |
| `UNNECESSARY_SCRIPT` | Multi-script | `None` | `None` | Student has more scripts than solution; ZSS compares student script to empty `Script` node → **delete** on `Script` |

### Suppression Rules

When a high-level structural error is detected, all child errors nested under that node are automatically suppressed (they are consequences of the parent error, not independent mistakes).

| Trigger tag | Suppresses errors whose context path starts with… |
|---|---|
| `MISSING_REPEAT` | `… > Repeat: N > …` |
| `UNNECESSARY_REPEAT` | `… > Repeat: N > …` |
| `MISSING_IF` | `… > If > …` |
| `UNNECESSARY_IF` | `… > If > …` |
| `MISSING_WHILE` | `… > While > …` |
| `UNNECESSARY_WHILE` | `… > While > …` |
| `MISSING_FOREVER` | `… > Forever > …` |
| `UNNECESSARY_FOREVER` | `… > Forever > …` |
| `MISSING_ACTION` | *(leaf node — nothing to suppress)* |
| `UNNECESSARY_ACTION` | *(leaf node — nothing to suppress)* |

---

## Layer 2 — Pedagogical Typology Tags

L2 tags are derived from L1 errors using three inputs:
1. **The L1 tag itself**
2. **The context path** (tells WHERE the error is: inside a repeat, inside a while, nested repeat, etc.)
3. **The solution program structure** (passed to `get_spy_typology`; used to distinguish REP from NREP, and to detect post-while sequence errors)

Cross-error analysis is also applied for `NREP_COUNTS_INVERTED`.

### Group SEQ — Flat Sequential Programs

Applies when the context path contains no control-flow constructs (`Repeat:`, `While`, `If`, `IfElse`, `Forever`).

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `SEQ_ACTION_MISSING` | SEQ | `MISSING_ACTION` | Context is flat (no loops or conditionals in path) AND solution has no While |
| `SEQ_ACTION_UNNECESSARY` | SEQ | `UNNECESSARY_ACTION` | Context is flat AND solution has no While |
| `SEQ_ACTION_WRONG_TYPE` | SEQ | `WRONG_ACTION` | Context is flat AND solution has no While |
| `SEQ_ACTION_ORDER_ERROR` | SEQ | `WRONG_NESTING` | Context is flat (action exists but at wrong position in the flat sequence) |

---

### Group REP — Single Repeat

Applies when the solution has exactly one level of `Repeat:` (not nested) and the error is inside or about that repeat.

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `REP_MISSING` | REP | `MISSING_REPEAT` | L1 context has repeat depth 1, solution does NOT have nested repeat |
| `REP_UNNECESSARY` | REP | `UNNECESSARY_REPEAT` | L1 tag is `UNNECESSARY_REPEAT` at any depth |
| `REP_COUNT_OFF_BY_ONE` | REP | `WRONG_REPEAT_COUNT` | Context depth = 1, solution is not NREP, `|student_N − solution_N| == 1` |
| `REP_COUNT_FAR_OFF` | REP | `WRONG_REPEAT_COUNT` | Context depth = 1, solution is not NREP, `|student_N − solution_N| > 1` |
| `REP_BODY_ACTION_MISSING` | REP | `MISSING_ACTION` | Context has repeat depth = 1, not NREP, action not inside an If body |
| `REP_BODY_ACTION_EXTRA` | REP | `UNNECESSARY_ACTION` | Context has repeat depth = 1, not NREP |
| `REP_BODY_ACTION_WRONG` | REP | `WRONG_ACTION` | Context has repeat depth = 1, not NREP, action not inside an If body |
| `REP_BODY_IF_MISSING` | REP | `MISSING_IF` | Context has repeat depth ≥ 1, not inside a While body |
| `REP_BODY_IF_UNNECESSARY` | REP | `UNNECESSARY_IF` | Context has repeat depth ≥ 1, not inside a While body |

---

### Group NREP — Nested Repeat (Outer / Inner)

Applies when the solution contains a `Repeat:` block that itself contains another `Repeat:` block.

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `NREP_OUTER_MISSING` | NREP | `MISSING_REPEAT` | Solution is NREP; L1 context has repeat depth = 1 (the outer repeat is absent) |
| `NREP_INNER_MISSING` | NREP | `MISSING_REPEAT` | Solution is NREP; L1 context has repeat depth ≥ 2 (outer present, inner absent) |
| `NREP_OUTER_COUNT_WRONG` | NREP | `WRONG_REPEAT_COUNT` | Solution is NREP; context depth = 1; counts not inverted |
| `NREP_INNER_COUNT_WRONG` | NREP | `WRONG_REPEAT_COUNT` | Solution is NREP; context depth ≥ 2; counts not inverted |
| `NREP_COUNTS_INVERTED` | NREP | `WRONG_REPEAT_COUNT` × 2 | Cross-error: depth-1 and depth-2 WRONG_REPEAT_COUNT both present AND `student_outer = solution_inner` AND `student_inner = solution_outer` |
| `NREP_INNER_BODY_ACTION_MISSING` | NREP | `MISSING_ACTION` | Context depth ≥ 2 (action inside the inner repeat body) |
| `NREP_INNER_BODY_ACTION_WRONG` | NREP | `WRONG_ACTION` | Context depth ≥ 2 (wrong action inside the inner repeat body) |
| `NREP_INTER_ACTION_MISSING` | NREP | `MISSING_ACTION` | Solution is NREP; context depth = 1 (action at outer-repeat level, between inner repeat and outer-body end) |
| `NREP_INTER_ACTION_WRONG` | NREP | `WRONG_ACTION` | Solution is NREP; context depth = 1 (wrong action at outer-repeat level) |

---

### Group IF — Conditional Errors

Applies to `If` / `IfElse` blocks at the top script level or nested inside a `Repeat:` body (but not inside a `While` body, which belongs to WIF).

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `IF_MISSING_TOP_LEVEL` | IF | `MISSING_IF`, `MISSING_IF_ELSE` | Not inside a While body AND context repeat depth = 0 |
| `IF_MISSING_IN_REPEAT` | IF | `MISSING_IF`, `MISSING_IF_ELSE` | Not inside a While body AND context repeat depth ≥ 1 (also emits `REP_BODY_IF_MISSING`) |
| `IF_WRONG_SENSOR` | IF | `WRONG_CONDITION` | Context contains `If > Condition:`, not inside a While body or compound condition (`CondLeft:`/`CondRight:`) |
| `IF_BODY_ACTION_MISSING` | IF | `MISSING_ACTION` | Context matches `If > (Container: | ThenContainer: | ElseContainer:)`, not inside a While body |
| `IF_BODY_ACTION_WRONG` | IF | `WRONG_ACTION` | Context matches `If > Container:` (or Then/Else), not inside a While body |

---

### Group WHILE — While Loop Errors

Applies to errors in or about a `While` block.

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `WHILE_MISSING` | WHILE | `MISSING_WHILE`, `MISSING_FOREVER` | L1 tag is `MISSING_WHILE` or `MISSING_FOREVER` |
| `WHILE_UNNECESSARY` | WHILE | `UNNECESSARY_WHILE`, `UNNECESSARY_FOREVER` | L1 tag is `UNNECESSARY_WHILE` or `UNNECESSARY_FOREVER` |
| `WHILE_WRONG_SENSOR` | WHILE | `WRONG_CONDITION` | Context contains `While > Condition:` AND no `Not` node in the condition path |
| `WHILE_MISSING_NOT` | WHILE | `WRONG_LOGIC_OP` | Context contains `While > Condition:` AND `new` label kind is `NOT` (solution has `not(…)`, student has bare captor) |
| `WHILE_UNNECESSARY_NOT` | WHILE | `WRONG_LOGIC_OP` | Context contains `While > Condition:` AND `current` label kind is `NOT` (student added `not(…)` where solution has bare captor) |
| `WHILE_WRONG_NEGATED_SENSOR` | WHILE | `WRONG_CONDITION` | Context contains `While > Condition:` AND `> Not` is present in the path (wrong captor inside a `not(…)`) |
| `WHILE_BODY_ACTION_MISSING` | WHILE | `MISSING_ACTION` | Context contains `While > Container:`, not inside a nested `If` body |
| `WHILE_BODY_ACTION_EXTRA` | WHILE | `UNNECESSARY_ACTION` | Context contains `While > Container:`, not inside a nested `If` body |
| `WHILE_BODY_ACTION_WRONG` | WHILE | `WRONG_ACTION` | Context contains `While > Container:`, not inside a nested `If` body |
| `WHILE_AFTER_SEQ_ACTION_MISSING` | WHILE | `MISSING_ACTION` | Context is flat (no control-flow in path) AND solution has a `While` (action is post-while at script level) |
| `WHILE_AFTER_SEQ_ACTION_WRONG` | WHILE | `WRONG_ACTION` | Context is flat AND solution has a `While` |

---

### Group WIF — While + If (Compound Control Flow)

Applies when the error is inside an `If` block that is itself inside a `While` body.

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `WIF_IF_MISSING` | WIF | `MISSING_IF`, `MISSING_IF_ELSE` | Context contains `While > Container:` AND only 1 such missing-if error in While body |
| `WIF_IF_UNNECESSARY` | WIF | `UNNECESSARY_IF`, `UNNECESSARY_IF_ELSE` | Context contains `While > Container:` AND only 1 such unnecessary-if error in While body |
| `WIF_IF_WRONG_SENSOR` | WIF | `WRONG_CONDITION` | Context matches `While > Container: > (If|IfElse) > Condition:` |
| `WIF_IF_BODY_ACTION_MISSING` | WIF | `MISSING_ACTION` | Context matches `While > Container: … (If|IfElse) … (Container:|ThenContainer:|ElseContainer:)` |
| `WIF_IF_BODY_ACTION_WRONG` | WIF | `WRONG_ACTION` | Same path pattern as above |
| `WIF_MULTIPLE_IFS_ERROR` | WIF | `MISSING_IF`, `UNNECESSARY_IF` | 2 or more If-structural errors are present inside the same While body (student has wrong number of If blocks) |

---

### Group COND — Compound Condition Errors

Applies to errors in compound logical conditions (`and`, `or`, `not`) regardless of whether they appear in an `If` or `While` context.

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `COND_MISSING_NOT` | COND | `WRONG_LOGIC_OP` | Not in While condition; `new` label kind is `NOT` (solution uses `not(…)`, student has bare captor) |
| `COND_UNNECESSARY_NOT` | COND | `WRONG_LOGIC_OP` | Not in While condition; `current` label kind is `NOT` (student added `not(…)` where solution has bare captor) |
| `COND_WRONG_LOGIC_OP` | COND | `WRONG_LOGIC_OP` | Both current and new are `AND`/`OR` (student used wrong binary operator) |
| `COND_WRONG_SENSOR_LEFT` | COND | `WRONG_CONDITION` | Context contains `CondLeft:` (wrong captor in left operand of `and`/`or`) |
| `COND_WRONG_SENSOR_RIGHT` | COND | `WRONG_CONDITION` | Context contains `CondRight:` (wrong captor in right operand of `and`/`or`) |
| `COND_MISSING_COMPOUND` | COND | `WRONG_LOGIC_OP` | `new` label kind is `AND` or `OR` (solution uses compound condition, student has simple captor) |
| `COND_UNNECESSARY_COMPOUND` | COND | `WRONG_LOGIC_OP` | `current` label kind is `AND` or `OR` (student uses compound condition, solution has simple captor) |

---

### Group MS — Multi-Script (Collaborateur / Multi-Robot Levels)

Applies when the level requires more than one robot script.

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `MS_MISSING_SCRIPT` | MS | `MISSING_SCRIPT` | L1 tag is `MISSING_SCRIPT` (solution has more scripts than student) |
| `MS_UNNECESSARY_SCRIPT` | MS | `UNNECESSARY_SCRIPT` | L1 tag is `UNNECESSARY_SCRIPT` (student has more scripts than solution) |

---

### Group STRUCT — Structural / Cross-Cutting

| Error Tag | Family | Triggering L1 Tag(s) | Detection Rule |
|---|---|---|---|
| `STRUCT_WRONG_NESTING` | STRUCT | `WRONG_NESTING` | `WRONG_NESTING` in a non-flat context (node repositioned inside a loop or conditional) |

---

## Context Path Format

The `context` field in every L1 error is a `" > "`-separated path from the tree root to the node, with array indices stripped for structural stability:

```
Program > Script > Repeat: 4 > If > Condition: > Captor: PathLeft
```

Key path segments and their meaning:

| Segment | Meaning |
|---|---|
| `Program` | Tree root |
| `Script` | Script block (one per robot) |
| `Repeat: N` | For-loop with N iterations |
| `If` / `IfElse` | Conditional block |
| `While` / `Forever` | Loop block |
| `Condition:` | Condition subtree wrapper |
| `Container:` | Body subtree wrapper (for While, If) |
| `ThenContainer:` | Then-branch wrapper (IfElse) |
| `ElseContainer:` | Else-branch wrapper (IfElse) |
| `CondLeft:` / `CondRight:` | Left / right operand of `And` / `Or` |
| `Not` / `And` / `Or` | Logical operator node |
| `Captor: X` | Sensor node (`WallFront`, `PathLeft`, `Exit`, …) |
| `Action: X` | Action node (`Forward`, `TurnLeft`, …) |

**Depth rule used by typology:**
- `context.count("Repeat:")` = 0 → flat/script level
- `context.count("Repeat:")` = 1 → inside a single repeat (or outer repeat of a nested structure)
- `context.count("Repeat:")` ≥ 2 → inside the inner repeat of a nested structure

---

## Complete Example: Level Familie→ Errors → Typology

### infiltration niveau17 — Nested Repeat
Solution: `repeat (2) { repeat (4) { forward; } turnleft; } forward; forward;`

| Student Code | L1 Errors | L2 Tags |
|---|---|---|
| `repeat (2) { repeat (4) { forward; } turnleft; } forward; forward;` | *(none)* | *(none)* |
| `repeat (4) { repeat (2) { forward; } turnleft; } forward; forward;` | `WRONG_REPEAT_COUNT(4→2)`, `WRONG_REPEAT_COUNT(2→4)` | `NREP_COUNTS_INVERTED` |
| `repeat (2) { repeat (3) { forward; } turnleft; } forward; forward;` | `WRONG_REPEAT_COUNT(3→4)` | `NREP_INNER_COUNT_WRONG` |
| `repeat (2) { repeat (4) { forward; } } forward; forward;` | `MISSING_ACTION(TurnLeft)` | `NREP_INTER_ACTION_MISSING` |
| `repeat (3) { repeat (4) { forward; } turnleft; } forward; forward;` | `WRONG_REPEAT_COUNT(3→2)` | `NREP_OUTER_COUNT_WRONG` |
| `repeat (2) { forward; } forward; forward;` | `MISSING_REPEAT` | `NREP_INNER_MISSING` |

### infiltration niveau20 — While + If
Solution: `while (not (exit)) { forward; if (wallfront) { turnleft; } }`

| Student Code | L1 Errors | L2 Tags |
|---|---|---|
| `while (not (exit)) { forward; if (wallfront) { turnleft; } }` | *(none)* | *(none)* |
| `while (exit) { forward; if (wallfront) { turnleft; } }` | `WRONG_LOGIC_OP(None→Not)` | `WHILE_MISSING_NOT` |
| `while (not (fieldgate)) { forward; if (wallfront) { turnleft; } }` | `WRONG_CONDITION(FieldGate→Exit)` | `WHILE_WRONG_NEGATED_SENSOR` |
| `while (not (exit)) { forward; }` | `MISSING_IF` | `WIF_IF_MISSING` |
| `while (not (exit)) { forward; if (pathleft) { turnleft; } }` | `WRONG_CONDITION(PathLeft→WallFront)` | `WIF_IF_WRONG_SENSOR` |
| `forward; turnleft;` | `MISSING_WHILE`, `UNNECESSARY_ACTION(…)` | `WHILE_MISSING`, `SEQ_ACTION_UNNECESSARY` |
