"""
Canonical SPY language identifiers (PascalCase, matching the XML format).
Both the text parser and the XML parser normalise to these labels.
"""

# ── Actions ───────────────────────────────────────────────────────────────────
ACTIONS = {
    "forward":   "Forward",
    "turnleft":  "TurnLeft",
    "turnright": "TurnRight",
    "wait":      "Wait",
    "activate":  "Activate",
    "turnback":  "TurnBack",
}

# ── Captors (sensor conditions) ───────────────────────────────────────────────
CAPTORS = {
    "wallfront":  "WallFront",
    "wallleft":   "WallLeft",
    "wallright":  "WallRight",
    "pathfront":  "PathFront",
    "pathleft":   "PathLeft",
    "pathright":  "PathRight",
    "enemy":      "Enemy",
    "redarea":    "RedArea",
    "fieldgate":  "FieldGate",
    "terminal":   "Terminal",
    "exit":       "Exit",
    "player":     "Player",
    "furniture":  "Furniture",
}

# ── Node label templates ───────────────────────────────────────────────────────
# Root wrappers
LABEL_PROGRAM    = "Program"
LABEL_SCRIPT     = "Script"

# Actions  →  "Action: Forward"
def action_label(canonical: str) -> str:
    return f"Action: {canonical}"

# Repeat   →  "Repeat: 4"
def repeat_label(n: int) -> str:
    return f"Repeat: {n}"

# Captors  →  "Captor: WallFront"
def captor_label(canonical: str) -> str:
    return f"Captor: {canonical}"

# Control structure labels
LABEL_IF          = "If"
LABEL_IF_ELSE     = "IfElse"
LABEL_WHILE       = "While"
LABEL_FOREVER     = "Forever"

# Condition / container wrapper labels (for structural clarity inside If/While)
LABEL_CONDITION   = "Condition:"
LABEL_CONTAINER   = "Container:"
LABEL_THEN        = "ThenContainer:"
LABEL_ELSE        = "ElseContainer:"
LABEL_COND_LEFT   = "CondLeft:"
LABEL_COND_RIGHT  = "CondRight:"

# Logical operators
LABEL_AND         = "And"
LABEL_OR          = "Or"
LABEL_NOT         = "Not"
