# SPY Error Annotation — Coverage Study

Estimates how well the library detects student errors across all levels
for which a reference solution is available.

**Definitions**

| Term | Definition |
|---|---|
| *correct* | Session ended with `success=True` |
| *semantic error* | `success=False`, `bugged=False`, code parseable — logic is wrong but program ran cleanly in SPY |
| *runtime error* | `success=False`, `bugged=True`, code parseable — SPY reported a runtime crash (robot collision, etc.) |
| *parse failure* | Our text parser raised a `ParseError` (malformed code text) |
| *coverage* | % of incorrect parseable submissions with ≥ 1 L1 error tag |

---

## 1. Overall Statistics

| Metric | Count | % of total sessions |
|---|---|---|
| Total sessions (levels with solutions) | 78,093 | 100% |
| Correct | 51,929 | 66.5% |
| Empty (no code submitted) | 5,735 | 7.3% |
| Incorrect parseable | 19,285 | 24.7% |
| &nbsp;&nbsp;↳ semantic errors | 17,442 | 22.3% |
| &nbsp;&nbsp;↳ runtime errors | 1,843 | 2.4% |
| Parse failures | 1,144 | 1.5% |

**Semantic vs Syntactic breakdown (among incorrect submissions):**

| Error type | Count | % of incorrect |
|---|---|---|
| Semantic errors (logic wrong, code runs) | 17,442 | 85.4% |
| Runtime errors (SPY crash, logic wrong) | 1,843 | 9.0% |
| Parse failures (syntactic) | 1,144 | 5.6% |

**Detection coverage:**

| Scope | Detected | Total | Coverage |
|---|---|---|---|
| All incorrect parseable | 19,037 | 19,285 | **98.7%** |
| Semantic errors only | 17,213 | 17,442 | **98.7%** |
| Runtime errors only | 1,824 | 1,843 | **99.0%** |

---

## 2. Per-Level Statistics

### Family: SEQ

| Level | Sessions | Correct | Empty | Parse fail | Semantic err | Runtime err | Coverage | Sem. coverage | Sem% of incorr | Syn% of incorr |
|---|---|---|---|---|---|---|---|---|---|---|
| `collaborateur/niveau03` | 3,423 | 2,243 | 260 | 0 | 859 | 61 | 100.0% | 100.0% | 93.4% | 0.0% |
| `collaborateur/niveau04` | 3,730 | 3,066 | 275 | 1 | 358 | 30 | 100.0% | 100.0% | 92.0% | 0.3% |
| `collaborateur/niveau05.2` | 2,484 | 886 | 122 | 0 | 1,472 | 4 | 99.8% | 99.8% | 99.7% | 0.0% |
| `collaborateur/niveau06` | 4,715 | 1,129 | 362 | 867 | 2,230 | 127 | 99.4% | 99.6% | 69.2% | 26.9% |
| `collaborateur/niveau07` | 2,570 | 955 | 208 | 4 | 1,401 | 2 | 99.9% | 99.9% | 99.6% | 0.3% |
| `collaborateur/niveau08` | 2,360 | 1,223 | 169 | 4 | 808 | 156 | 91.3% | 90.3% | 83.5% | 0.4% |
| `explorateur/niveau01` | 3,988 | 3,690 | 293 | 0 | 5 | 0 | 0.0% | 0.0% | 100.0% | 0.0% |
| `explorateur/niveau02` | 3,833 | 3,661 | 160 | 0 | 8 | 4 | 75.0% | 62.5% | 66.7% | 0.0% |
| `explorateur/niveau03` | 4,166 | 3,564 | 116 | 0 | 212 | 274 | 93.8% | 86.8% | 43.6% | 0.0% |
| `explorateur/niveau04` | 4,566 | 3,837 | 163 | 0 | 423 | 143 | 98.8% | 98.3% | 74.7% | 0.0% |
| `explorateur/niveau05` | 4,820 | 3,744 | 219 | 0 | 797 | 60 | 99.9% | 99.9% | 93.0% | 0.0% |
| `explorateur/niveau06` | 4,185 | 3,298 | 179 | 0 | 655 | 53 | 99.0% | 98.9% | 92.5% | 0.0% |
| `explorateur/niveau07` | 3,685 | 2,962 | 226 | 1 | 460 | 36 | 98.6% | 98.5% | 92.6% | 0.2% |
| `infiltration/niveau01` | 615 | 465 | 145 | 3 | 2 | 0 | 0.0% | 0.0% | 40.0% | 60.0% |
| `infiltration/niveau02` | 437 | 395 | 40 | 0 | 2 | 0 | 50.0% | 50.0% | 100.0% | 0.0% |
| `infiltration/niveau03` | 402 | 365 | 36 | 0 | 1 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |
| `infiltration/niveau04` | 411 | 288 | 51 | 1 | 56 | 15 | 59.2% | 50.0% | 77.8% | 1.4% |
| `infiltration/niveau05` | 323 | 262 | 36 | 0 | 23 | 2 | 92.0% | 91.3% | 92.0% | 0.0% |
| `infiltration/niveau06` | 288 | 232 | 40 | 0 | 16 | 0 | 93.8% | 93.8% | 100.0% | 0.0% |
| `infiltration/niveau07` | 2,455 | 2,034 | 269 | 12 | 15 | 125 | 97.9% | 93.3% | 9.9% | 7.9% |
| `infiltration/niveau09` | 327 | 228 | 69 | 0 | 28 | 2 | 100.0% | 100.0% | 93.3% | 0.0% |
| `infiltration/niveau10` | 2,127 | 1,605 | 145 | 67 | 266 | 44 | 99.7% | 100.0% | 70.6% | 17.8% |
| `repetiteur/niveau01` | 1,231 | 1,097 | 85 | 0 | 46 | 3 | 93.9% | 93.5% | 93.9% | 0.0% |
| `tutoriel/tutoriel` | 2,831 | 2,500 | 326 | 0 | 4 | 1 | 40.0% | 25.0% | 80.0% | 0.0% |
| **Total (SEQ)** | **59,972** | **43,729** | **3,994** | **960** | **10,147** | **1,142** | **98.2%** | **98.1%** | **82.8%** | **7.8%** |

### Family: REP

| Level | Sessions | Correct | Empty | Parse fail | Semantic err | Runtime err | Coverage | Sem. coverage | Sem% of incorr | Syn% of incorr |
|---|---|---|---|---|---|---|---|---|---|---|
| `infiltration/niveau11` | 234 | 164 | 32 | 0 | 38 | 0 | 100.0% | 100.0% | 100.0% | 0.0% |
| `infiltration/niveau12` | 597 | 298 | 61 | 0 | 226 | 12 | 100.0% | 100.0% | 95.0% | 0.0% |
| `infiltration/niveau18` | 184 | 113 | 40 | 0 | 28 | 3 | 100.0% | 100.0% | 90.3% | 0.0% |
| `repetiteur/niveau02` | 1,588 | 1,018 | 113 | 0 | 436 | 21 | 98.2% | 98.2% | 95.4% | 0.0% |
| `repetiteur/niveau03` | 1,382 | 936 | 85 | 0 | 350 | 11 | 96.7% | 96.6% | 97.0% | 0.0% |
| `repetiteur/niveau04` | 1,128 | 790 | 66 | 0 | 232 | 40 | 97.1% | 96.6% | 85.3% | 0.0% |
| `repetiteur/niveau06` | 2,392 | 1,020 | 169 | 0 | 1,157 | 46 | 99.8% | 99.8% | 96.2% | 0.0% |
| `repetiteur/niveau07` | 2,772 | 1,207 | 253 | 0 | 1,202 | 110 | 99.8% | 99.8% | 91.6% | 0.0% |
| `repetiteur/niveau08.2` | 1,028 | 219 | 92 | 0 | 651 | 66 | 100.0% | 100.0% | 90.8% | 0.0% |
| **Total (REP)** | **11,305** | **5,765** | **911** | **0** | **4,320** | **309** | **99.3%** | **99.3%** | **93.3%** | **0.0%** |

### Family: REP+IF

| Level | Sessions | Correct | Empty | Parse fail | Semantic err | Runtime err | Coverage | Sem. coverage | Sem% of incorr | Syn% of incorr |
|---|---|---|---|---|---|---|---|---|---|---|
| `infiltration/niveau14` | 1,008 | 436 | 125 | 3 | 359 | 85 | 100.0% | 100.0% | 80.3% | 0.7% |
| **Total (REP+IF)** | **1,008** | **436** | **125** | **3** | **359** | **85** | **100.0%** | **100.0%** | **80.3%** | **0.7%** |

### Family: NREP

| Level | Sessions | Correct | Empty | Parse fail | Semantic err | Runtime err | Coverage | Sem. coverage | Sem% of incorr | Syn% of incorr |
|---|---|---|---|---|---|---|---|---|---|---|
| `infiltration/niveau17` | 305 | 182 | 54 | 0 | 58 | 11 | 100.0% | 100.0% | 84.1% | 0.0% |
| `repetiteur/niveau05` | 3,465 | 681 | 329 | 0 | 2,273 | 182 | 99.8% | 99.9% | 92.6% | 0.0% |
| **Total (NREP)** | **3,770** | **863** | **383** | **0** | **2,331** | **193** | **99.8%** | **99.9%** | **92.4%** | **0.0%** |

### Family: WHILE

| Level | Sessions | Correct | Empty | Parse fail | Semantic err | Runtime err | Coverage | Sem. coverage | Sem% of incorr | Syn% of incorr |
|---|---|---|---|---|---|---|---|---|---|---|
| `infiltration/niveau13` | 412 | 131 | 58 | 7 | 175 | 41 | 100.0% | 100.0% | 78.5% | 3.1% |
| `infiltration/niveau15` | 489 | 396 | 59 | 1 | 10 | 23 | 90.9% | 80.0% | 29.4% | 2.9% |
| `infiltration/niveau19` | 247 | 134 | 55 | 0 | 49 | 9 | 100.0% | 100.0% | 84.5% | 0.0% |
| **Total (WHILE)** | **1,148** | **661** | **172** | **8** | **234** | **73** | **99.0%** | **99.1%** | **74.3%** | **2.5%** |

### Family: WIF

| Level | Sessions | Correct | Empty | Parse fail | Semantic err | Runtime err | Coverage | Sem. coverage | Sem% of incorr | Syn% of incorr |
|---|---|---|---|---|---|---|---|---|---|---|
| `infiltration/niveau16` | 384 | 228 | 60 | 4 | 51 | 41 | 98.9% | 100.0% | 53.1% | 4.2% |
| `infiltration/niveau20` | 506 | 247 | 90 | 169 | 0 | 0 | — | — | 0.0% | 100.0% |
| **Total (WIF)** | **890** | **475** | **150** | **173** | **51** | **41** | **98.9%** | **100.0%** | **19.2%** | **65.3%** |

---

## 3. Coverage by Family

| Family | Levels | Total sessions | Incorrect parseable | Coverage | Semantic coverage |
|---|---|---|---|---|---|
| SEQ | 24 | 59,972 | 11,289 | 98.2% | 98.1% |
| REP | 9 | 11,305 | 4,629 | 99.3% | 99.3% |
| REP+IF | 1 | 1,008 | 444 | 100.0% | 100.0% |
| NREP | 2 | 3,770 | 2,524 | 99.8% | 99.9% |
| WHILE | 3 | 1,148 | 307 | 99.0% | 99.1% |
| WIF | 2 | 890 | 92 | 98.9% | 100.0% |
| **ALL** | **41** | **78,093** | **19,285** | **98.7%** | **98.7%** |

---

## 4. Anomaly Analysis and Undetected Error Notes

### 4.1 Specific Anomalies

#### `explorateur/niveau01` — 0% semantic coverage (5 cases)

All 5 "semantic errors" on this level are **not true library failures**. The students
submitted `erty { forward; }` or `karl { forward; }` — code that matches the solution
exactly (distance = 0). The library correctly returns no errors. The `success=False`
flag in these sessions is likely a SPY game artefact (e.g., the student closed the
level before the success was registered). The library behaves correctly here.

#### `infiltration/niveau20` — 100% parse failures (169 sessions)

All 169 incorrect sessions on this level produced a `ParseError`. Inspection reveals
the cause: students used **slash-separated script names** (`bob/karl { … }`), e.g.:

```
bob/karl { if (not (wallfront)) { repeat (6) { forward; } } else { turnleft; } }
```

The current text parser only accepts simple alphanumeric identifiers (no `/`) as script
names. This is a parser limitation — these submissions would need a grammar extension
to handle `/`-named scripts. They are counted as parse failures in this study.

**If fixed**, the effective parse-failure rate would drop from **5.6% to ~4.7%** of
incorrect submissions, and total coverage would rise from **98.7% to ~98.8%**.

---

### 4.2 General Causes of Undetected Errors

Undetected errors are cases where `success=False`, the code is parseable,
and `get_spy_errors` returned an empty list.

- **Correct code, wrong game state** (`explorateur/niveau01`): student's code
  matches the solution (distance = 0) but SPY did not record a success event.
  The library correctly produces no errors — the `success=False` is a data artefact.
- **Multiple valid solutions**: some levels accept more than one structurally
  distinct correct program; if the student's alternative is not in the solution set
  the library returns the closest solution with distance > 0 but may not flag an error
  when the student's code differs only trivially.
- **Equivalent solutions**: a program structurally different from the reference
  still solves the level visually. ZSS measures structural distance, not semantic
  equivalence, so it may flag differences that are not actual mistakes.
- **Tutorial levels** (`tutoriel/tutoriel`): no meaningful solution script is
  provided; only 5 semantic errors were recorded and detection is partial (40%).
- **Bugged + 0-distance**: a program that triggers a SPY runtime crash but is
  structurally identical to the reference solution gets distance = 0 → no annotation.

---

### 4.3 Coverage Scope Limitations

This study covers **41 levels** out of 119 unique levels observed in the dataset (34%).
The uncovered levels include:

| Level group | Reason not covered |
|---|---|
| `blocklymaze/` (10 levels) | XMLs not available on the SPY server |
| `tutoriel/` (createscript, nommerscript, ouvrirporte) | No solution script in XML |
| `selectionneur/` (niveau02–05) | XMLs not available |
| `infiltration/` (niveau00, niveau08) | XMLs not available |
| `expilecodesperdus/`, `operationrobotrescue/` | Research/experimental levels |
| `localfiles/`, `ectel/`, `eiah/` | Local or experimental levels |

The 41 covered levels account for **~71% of all student sessions** in the dataset
(78,093 of ~109,000 total sessions), so the coverage estimate is representative of
the mainstream game progression.
