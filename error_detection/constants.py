"""
SPY error type tags — two layers.

Layer 1  (structural): emitted directly from Zhang-Shasha edit operations.
Layer 2  (typology):   emitted by error_checks.get_spy_typology(); maps L1 tags
                       + context paths to pedagogically-meaningful categories.
"""

# ══════════════════════════════════════════════════════════════════════════════
# LAYER 1 — Structural tags
# ══════════════════════════════════════════════════════════════════════════════

# ── Actions ───────────────────────────────────────────────────────────────────
MISSING_ACTION       = "MISSING_ACTION"
UNNECESSARY_ACTION   = "UNNECESSARY_ACTION"
WRONG_ACTION         = "WRONG_ACTION"

# ── Repeat (for-loop) ─────────────────────────────────────────────────────────
MISSING_REPEAT       = "MISSING_REPEAT"
UNNECESSARY_REPEAT   = "UNNECESSARY_REPEAT"
WRONG_REPEAT_COUNT   = "WRONG_REPEAT_COUNT"

# ── Conditional ───────────────────────────────────────────────────────────────
MISSING_IF           = "MISSING_IF"
UNNECESSARY_IF       = "UNNECESSARY_IF"
MISSING_IF_ELSE      = "MISSING_IF_ELSE"
UNNECESSARY_IF_ELSE  = "UNNECESSARY_IF_ELSE"

# ── While ─────────────────────────────────────────────────────────────────────
MISSING_WHILE        = "MISSING_WHILE"
UNNECESSARY_WHILE    = "UNNECESSARY_WHILE"

# ── Forever ───────────────────────────────────────────────────────────────────
MISSING_FOREVER      = "MISSING_FOREVER"
UNNECESSARY_FOREVER  = "UNNECESSARY_FOREVER"

# ── Condition / captor ────────────────────────────────────────────────────────
WRONG_CONDITION      = "WRONG_CONDITION"   # wrong sensor (captor), update or insert/delete
WRONG_LOGIC_OP       = "WRONG_LOGIC_OP"   # and/or/not mismatch; current or new may be None

# ── Structural / positional ───────────────────────────────────────────────────
WRONG_NESTING        = "WRONG_NESTING"
MISSING_SCRIPT       = "MISSING_SCRIPT"
UNNECESSARY_SCRIPT   = "UNNECESSARY_SCRIPT"


# ══════════════════════════════════════════════════════════════════════════════
# LAYER 2 — Pedagogical typology tags
# Grouped by the structural pattern that characterises each level family.
# ══════════════════════════════════════════════════════════════════════════════

# ── Group SEQ — Flat sequential programs (no loops/conditionals) ──────────────
SEQ_ACTION_MISSING       = "SEQ_ACTION_MISSING"        # required action absent from flat sequence
SEQ_ACTION_UNNECESSARY   = "SEQ_ACTION_UNNECESSARY"    # extra action in flat sequence
SEQ_ACTION_WRONG_TYPE    = "SEQ_ACTION_WRONG_TYPE"     # right position, wrong action type
SEQ_ACTION_ORDER_ERROR   = "SEQ_ACTION_ORDER_ERROR"    # action present but in wrong order

# ── Group REP — Simple (single) repeat ────────────────────────────────────────
REP_MISSING              = "REP_MISSING"               # no repeat at all
REP_UNNECESSARY          = "REP_UNNECESSARY"           # repeat written where not needed
REP_COUNT_OFF_BY_ONE     = "REP_COUNT_OFF_BY_ONE"      # wrong N, |diff|=1
REP_COUNT_FAR_OFF        = "REP_COUNT_FAR_OFF"         # wrong N, |diff|>1
REP_BODY_ACTION_MISSING  = "REP_BODY_ACTION_MISSING"   # action missing in repeat body
REP_BODY_ACTION_EXTRA    = "REP_BODY_ACTION_EXTRA"     # extra action in repeat body
REP_BODY_ACTION_WRONG    = "REP_BODY_ACTION_WRONG"     # wrong action type in repeat body
REP_BODY_IF_MISSING      = "REP_BODY_IF_MISSING"       # if block missing inside repeat
REP_BODY_IF_UNNECESSARY  = "REP_BODY_IF_UNNECESSARY"   # extra if block inside repeat

# ── Group NREP — Nested repeat (outer/inner) ──────────────────────────────────
NREP_OUTER_MISSING       = "NREP_OUTER_MISSING"        # outer repeat entirely absent
NREP_INNER_MISSING       = "NREP_INNER_MISSING"        # inner repeat absent (outer present)
NREP_OUTER_COUNT_WRONG   = "NREP_OUTER_COUNT_WRONG"    # outer iteration count wrong
NREP_INNER_COUNT_WRONG   = "NREP_INNER_COUNT_WRONG"    # inner iteration count wrong
NREP_COUNTS_INVERTED     = "NREP_COUNTS_INVERTED"      # student swapped inner/outer counts
NREP_INNER_BODY_ACTION_MISSING = "NREP_INNER_BODY_ACTION_MISSING"  # action missing inside inner repeat
NREP_INNER_BODY_ACTION_WRONG   = "NREP_INNER_BODY_ACTION_WRONG"    # wrong action inside inner repeat
NREP_INTER_ACTION_MISSING      = "NREP_INTER_ACTION_MISSING"       # action between inner repeat and outer body missing
NREP_INTER_ACTION_WRONG        = "NREP_INTER_ACTION_WRONG"         # wrong action between repeats (at outer body level)

# ── Group IF — Conditional errors ─────────────────────────────────────────────
IF_MISSING_TOP_LEVEL         = "IF_MISSING_TOP_LEVEL"        # if absent at script level
IF_MISSING_IN_REPEAT         = "IF_MISSING_IN_REPEAT"        # if absent inside a repeat body
IF_WRONG_SENSOR              = "IF_WRONG_SENSOR"             # if has wrong captor (top-level or in repeat)
IF_BODY_ACTION_MISSING       = "IF_BODY_ACTION_MISSING"      # action missing in if-body
IF_BODY_ACTION_WRONG         = "IF_BODY_ACTION_WRONG"        # wrong action in if-body

# ── Group WHILE — While loop errors ───────────────────────────────────────────
WHILE_MISSING                = "WHILE_MISSING"               # while entirely absent
WHILE_UNNECESSARY            = "WHILE_UNNECESSARY"           # while written where not needed
WHILE_WRONG_SENSOR           = "WHILE_WRONG_SENSOR"          # wrong sensor in while condition (no negation involved)
WHILE_MISSING_NOT            = "WHILE_MISSING_NOT"           # student omitted 'not' in while condition
WHILE_UNNECESSARY_NOT        = "WHILE_UNNECESSARY_NOT"       # student added 'not' when solution has simple captor
WHILE_WRONG_NEGATED_SENSOR   = "WHILE_WRONG_NEGATED_SENSOR"  # not(...) present but wrong sensor
WHILE_BODY_ACTION_MISSING    = "WHILE_BODY_ACTION_MISSING"   # action missing in while body
WHILE_BODY_ACTION_EXTRA      = "WHILE_BODY_ACTION_EXTRA"     # extra action in while body
WHILE_BODY_ACTION_WRONG      = "WHILE_BODY_ACTION_WRONG"     # wrong action type in while body
WHILE_AFTER_SEQ_ACTION_MISSING = "WHILE_AFTER_SEQ_ACTION_MISSING"  # action after while (at script level) missing
WHILE_AFTER_SEQ_ACTION_WRONG   = "WHILE_AFTER_SEQ_ACTION_WRONG"    # wrong action after while at script level

# ── Group WIF — While + If (compound pattern) ────────────────────────────────
WIF_IF_MISSING               = "WIF_IF_MISSING"              # if block missing inside while body
WIF_IF_UNNECESSARY           = "WIF_IF_UNNECESSARY"          # extra if inside while
WIF_IF_WRONG_SENSOR          = "WIF_IF_WRONG_SENSOR"         # if has wrong sensor inside while
WIF_IF_BODY_ACTION_MISSING   = "WIF_IF_BODY_ACTION_MISSING"  # action missing inside if-body inside while
WIF_IF_BODY_ACTION_WRONG     = "WIF_IF_BODY_ACTION_WRONG"    # wrong action inside if-body inside while
WIF_MULTIPLE_IFS_ERROR       = "WIF_MULTIPLE_IFS_ERROR"      # wrong number of if blocks inside while

# ── Group COND — Compound condition errors ────────────────────────────────────
COND_MISSING_NOT             = "COND_MISSING_NOT"            # 'not' operator missing
COND_UNNECESSARY_NOT         = "COND_UNNECESSARY_NOT"        # 'not' operator added where not needed
COND_WRONG_LOGIC_OP          = "COND_WRONG_LOGIC_OP"         # 'and' vs 'or' mismatch
COND_WRONG_SENSOR_LEFT       = "COND_WRONG_SENSOR_LEFT"      # wrong sensor in left operand of and/or
COND_WRONG_SENSOR_RIGHT      = "COND_WRONG_SENSOR_RIGHT"     # wrong sensor in right operand of and/or
COND_MISSING_COMPOUND        = "COND_MISSING_COMPOUND"       # solution uses and/or but student has simple captor
COND_UNNECESSARY_COMPOUND    = "COND_UNNECESSARY_COMPOUND"   # student uses and/or but solution has simple captor

# ── Group MS — Multi-script errors (collaborateur, multi-robot levels) ────────
MS_MISSING_SCRIPT            = "MS_MISSING_SCRIPT"
MS_UNNECESSARY_SCRIPT        = "MS_UNNECESSARY_SCRIPT"

# ── Group STRUCT — Structural / cross-cutting ─────────────────────────────────
STRUCT_WRONG_NESTING         = "STRUCT_WRONG_NESTING"        # node exists but under wrong parent
