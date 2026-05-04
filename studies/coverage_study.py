"""
coverage_study.py
=================
Estimate the error-detection coverage of the SPY error annotation library.

For every level that has a reference solution, and for every student submission
to that level, we classify each submission as:

  correct       – session ended with success=True
  semantic      – success=False, bugged=False, code is parseable
                  (code ran cleanly in SPY but did not solve the level)
  runtime       – success=False, bugged=True, code is parseable
                  (code ran in SPY but crashed — still a logic error)
  parse_failure – our text parser raised a ParseError
  empty         – no code was submitted in the session

Coverage is measured only over INCORRECT parseable submissions (semantic + runtime):
  detected    – at least one L1 error tag was returned
  undetected  – zero L1 error tags (library missed the error)

Outputs
-------
  studies/coverage_report.md   – human-readable Markdown tables
  studies/coverage_report.csv  – machine-readable per-level stats

Usage
-----
  cd /home/bkirouch/PycharmProjects/spy/spy-error-annotation
  /home/bkirouch/PycharmProjects/spy/spy-modelisation/.venv/bin/python studies/coverage_study.py
"""

from __future__ import annotations

import csv
import os
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import joblib
from tqdm import tqdm

from data_extraction.extract_submissions import load_trajectories
from error_detection.error_diagnosis import get_spy_errors
from spy_ast.text_parser import parse_student_code, ParseError
from spy_ast.xml_parser import parse_xml_solutions
from spy_ast.node import Node
from error_detection.error_typology import _solution_features

# ── Paths ──────────────────────────────────────────────────────────────────────

TRAJECTORIES_PATH = "data/student_trajectories.joblib"
SOLUTIONS_CACHE   = "data/solutions_cache"
OUTPUT_DIR        = "studies"
REPORT_MD         = os.path.join(OUTPUT_DIR, "coverage_report.md")
REPORT_CSV        = os.path.join(OUTPUT_DIR, "coverage_report.csv")


# ── Level family inference ─────────────────────────────────────────────────────

def _infer_family(solution_progs: list[Node]) -> str:
    """
    Return the dominant pedagogical family of a level based on its solution AST.
    Uses the first (or only) script of the best solution.
    """
    if not solution_progs:
        return "UNKNOWN"
    # Use the first solution (usually the canonical one)
    prog = solution_progs[0]
    feats = _solution_features(prog.children[0] if prog.children else prog)

    n_scripts = len(prog.children)

    if n_scripts > 1:
        return "MS"
    if "has_while" in feats and "has_while_if" in feats:
        return "WIF"
    if "has_while" in feats:
        return "WHILE"
    if "has_nested_repeat" in feats:
        return "NREP"
    if "has_repeat" in feats and "has_rep_if" in feats:
        return "REP+IF"
    if "has_repeat" in feats:
        return "REP"
    if "has_if" in feats:
        return "IF"
    return "SEQ"


# ── Load data ──────────────────────────────────────────────────────────────────

def _load_solution_xmls(cache_dir: str) -> dict[str, str]:
    """Return {level_path: xml_text} for all cached solutions."""
    xmls: dict[str, str] = {}
    for fname in os.listdir(cache_dir):
        if not fname.endswith(".xml"):
            continue
        level_path = fname.replace("__", "/")
        fpath = os.path.join(cache_dir, fname)
        with open(fpath, encoding="utf-8") as fh:
            xmls[level_path] = fh.read()
    return xmls


# ── Per-level stats container ──────────────────────────────────────────────────

class LevelStats:
    __slots__ = (
        "level", "family",
        "total", "correct", "empty",
        "parse_failure",
        "semantic", "semantic_detected",
        "runtime", "runtime_detected",
    )

    def __init__(self, level: str, family: str):
        self.level   = level
        self.family  = family
        self.total   = 0
        self.correct = 0
        self.empty   = 0
        self.parse_failure    = 0
        self.semantic         = 0
        self.semantic_detected = 0
        self.runtime          = 0
        self.runtime_detected = 0

    @property
    def incorrect_parseable(self) -> int:
        return self.semantic + self.runtime

    @property
    def incorrect_detected(self) -> int:
        return self.semantic_detected + self.runtime_detected

    @property
    def coverage(self) -> float | None:
        n = self.incorrect_parseable
        return self.incorrect_detected / n if n else None

    @property
    def semantic_coverage(self) -> float | None:
        n = self.semantic
        return self.semantic_detected / n if n else None

    def to_dict(self) -> dict:
        cov = self.coverage
        sem_cov = self.semantic_coverage
        inc = self.incorrect_parseable
        inc_all = inc + self.parse_failure
        return {
            "level":            self.level,
            "family":           self.family,
            "total_sessions":   self.total,
            "correct":          self.correct,
            "empty":            self.empty,
            "parse_failure":    self.parse_failure,
            "semantic_errors":  self.semantic,
            "runtime_errors":   self.runtime,
            "incorrect_parseable": inc,
            "detected":         self.incorrect_detected,
            "undetected":       inc - self.incorrect_detected,
            "coverage_pct":     round(cov * 100, 1) if cov is not None else None,
            "semantic_coverage_pct": round(sem_cov * 100, 1) if sem_cov is not None else None,
            "pct_semantic_of_incorrect":
                round(self.semantic / inc_all * 100, 1) if inc_all else None,
            "pct_syntactic_of_incorrect":
                round(self.parse_failure / inc_all * 100, 1) if inc_all else None,
        }


# ── Main analysis ──────────────────────────────────────────────────────────────

def run_study() -> list[LevelStats]:
    print("[1/4] Loading trajectories …")
    trajectories = load_trajectories(TRAJECTORIES_PATH)

    print("[2/4] Loading solution XMLs …")
    xml_map = _load_solution_xmls(SOLUTIONS_CACHE)

    # Preparse solutions (avoid reparsing for every submission)
    parsed_solutions: dict[str, list[Node]] = {}
    families: dict[str, str] = {}
    for level_path, xml_text in xml_map.items():
        try:
            progs = parse_xml_solutions(xml_text)
            if progs:
                parsed_solutions[level_path] = progs
                families[level_path] = _infer_family(progs)
        except Exception:
            pass

    print(f"    {len(parsed_solutions)} levels with parseable solutions")

    # Collect all submissions that belong to levels with solutions
    level_subs: dict[str, list] = defaultdict(list)
    for student_id, level_dict in trajectories.items():
        for level_path, submissions in level_dict.items():
            if level_path in parsed_solutions:
                level_subs[level_path].extend(submissions)

    total_relevant = sum(len(v) for v in level_subs.values())
    print(f"    {total_relevant} submissions across covered levels")

    print("[3/4] Running error detection …")
    stats_map: dict[str, LevelStats] = {
        level: LevelStats(level, families[level])
        for level in parsed_solutions
    }

    t0 = time.time()
    processed = 0

    for level_path, subs in tqdm(level_subs.items(), desc="Levels"):
        st   = stats_map[level_path]
        xml  = xml_map[level_path]

        for sub in subs:
            st.total += 1

            # ── Empty submission ────────────────────────────────────────────
            if not sub.student_code or not sub.student_code.strip():
                st.empty += 1
                continue

            # ── Correct ─────────────────────────────────────────────────────
            if sub.success:
                st.correct += 1
                continue

            # ── Try to parse ─────────────────────────────────────────────────
            try:
                parse_student_code(sub.student_code)
            except ParseError:
                st.parse_failure += 1
                continue

            # ── Incorrect parseable → run error detection ────────────────────
            try:
                dist, errors = get_spy_errors(sub.student_code, [xml])
            except Exception:
                # Unexpected error in detection — count as undetected
                errors = []

            detected = len(errors) > 0

            if sub.bugged:
                st.runtime += 1
                if detected:
                    st.runtime_detected += 1
            else:
                st.semantic += 1
                if detected:
                    st.semantic_detected += 1

            processed += 1

    elapsed = time.time() - t0
    print(f"    Processed {processed} incorrect submissions in {elapsed:.1f}s")

    return list(stats_map.values())


# ── Markdown report ────────────────────────────────────────────────────────────

_FAMILY_ORDER = ["SEQ", "REP", "REP+IF", "NREP", "IF", "WHILE", "WIF", "MS", "UNKNOWN"]


def _family_sort_key(st: LevelStats) -> tuple:
    try:
        fi = _FAMILY_ORDER.index(st.family)
    except ValueError:
        fi = 99
    return (fi, st.level)


def write_markdown(stats: list[LevelStats], path: str) -> None:
    stats_sorted = sorted(stats, key=_family_sort_key)

    # ── Overall totals ─────────────────────────────────────────────────────────
    total          = sum(s.total for s in stats)
    correct        = sum(s.correct for s in stats)
    empty          = sum(s.empty for s in stats)
    parse_failure  = sum(s.parse_failure for s in stats)
    semantic       = sum(s.semantic for s in stats)
    runtime        = sum(s.runtime for s in stats)
    sem_det        = sum(s.semantic_detected for s in stats)
    run_det        = sum(s.runtime_detected for s in stats)
    inc_parseable  = semantic + runtime
    inc_all        = inc_parseable + parse_failure
    overall_cov    = (sem_det + run_det) / inc_parseable * 100 if inc_parseable else 0
    sem_cov        = sem_det / semantic * 100 if semantic else 0
    pct_sem        = semantic / inc_all * 100 if inc_all else 0
    pct_syn        = parse_failure / inc_all * 100 if inc_all else 0

    lines: list[str] = []
    lines.append("# SPY Error Annotation — Coverage Study")
    lines.append("")
    lines.append("Estimates how well the library detects student errors across all levels")
    lines.append("for which a reference solution is available.")
    lines.append("")
    lines.append("**Definitions**")
    lines.append("")
    lines.append("| Term | Definition |")
    lines.append("|---|---|")
    lines.append("| *correct* | Session ended with `success=True` |")
    lines.append("| *semantic error* | `success=False`, `bugged=False`, code parseable — "
                 "logic is wrong but program ran cleanly in SPY |")
    lines.append("| *runtime error* | `success=False`, `bugged=True`, code parseable — "
                 "SPY reported a runtime crash (robot collision, etc.) |")
    lines.append("| *parse failure* | Our text parser raised a `ParseError` "
                 "(malformed code text) |")
    lines.append("| *coverage* | % of incorrect parseable submissions with ≥ 1 L1 error tag |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. Overall Statistics")
    lines.append("")
    lines.append(f"| Metric | Count | % of total sessions |")
    lines.append("|---|---|---|")
    lines.append(f"| Total sessions (levels with solutions) | {total:,} | 100% |")
    lines.append(f"| Correct | {correct:,} | {correct/total*100:.1f}% |")
    lines.append(f"| Empty (no code submitted) | {empty:,} | {empty/total*100:.1f}% |")
    lines.append(f"| Incorrect parseable | {inc_parseable:,} | {inc_parseable/total*100:.1f}% |")
    lines.append(f"| &nbsp;&nbsp;↳ semantic errors | {semantic:,} | {semantic/total*100:.1f}% |")
    lines.append(f"| &nbsp;&nbsp;↳ runtime errors | {runtime:,} | {runtime/total*100:.1f}% |")
    lines.append(f"| Parse failures | {parse_failure:,} | {parse_failure/total*100:.1f}% |")
    lines.append("")
    lines.append("**Semantic vs Syntactic breakdown (among incorrect submissions):**")
    lines.append("")
    lines.append(f"| Error type | Count | % of incorrect |")
    lines.append("|---|---|---|")
    lines.append(f"| Semantic errors (logic wrong, code runs) | {semantic:,} | {pct_sem:.1f}% |")
    lines.append(f"| Runtime errors (SPY crash, logic wrong) | {runtime:,} | {runtime/inc_all*100:.1f}% |")
    lines.append(f"| Parse failures (syntactic) | {parse_failure:,} | {pct_syn:.1f}% |")
    lines.append("")
    lines.append("**Detection coverage:**")
    lines.append("")
    lines.append(f"| Scope | Detected | Total | Coverage |")
    lines.append("|---|---|---|---|")
    lines.append(f"| All incorrect parseable | {sem_det+run_det:,} | {inc_parseable:,} | **{overall_cov:.1f}%** |")
    lines.append(f"| Semantic errors only | {sem_det:,} | {semantic:,} | **{sem_cov:.1f}%** |")
    lines.append(f"| Runtime errors only | {run_det:,} | {runtime:,} | "
                 f"**{run_det/runtime*100:.1f}%** |" if runtime else
                 "| Runtime errors only | — | 0 | — |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. Per-Level Statistics")
    lines.append("")

    # ── Group by family ────────────────────────────────────────────────────────
    from itertools import groupby
    for family, group_iter in groupby(stats_sorted, key=lambda s: s.family):
        group = list(group_iter)
        lines.append(f"### Family: {family}")
        lines.append("")
        lines.append("| Level | Sessions | Correct | Empty | Parse fail | Semantic err | Runtime err | Coverage | Sem. coverage | Sem% of incorr | Syn% of incorr |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|")

        for s in group:
            d = s.to_dict()
            cov_str   = f"{d['coverage_pct']:.1f}%" if d['coverage_pct'] is not None else "—"
            sem_c_str = f"{d['semantic_coverage_pct']:.1f}%" if d['semantic_coverage_pct'] is not None else "—"
            pct_s_str = f"{d['pct_semantic_of_incorrect']:.1f}%" if d['pct_semantic_of_incorrect'] is not None else "—"
            pct_sy_str = f"{d['pct_syntactic_of_incorrect']:.1f}%" if d['pct_syntactic_of_incorrect'] is not None else "—"
            short_name = s.level.replace("levels/", "").replace(".xml", "")
            lines.append(
                f"| `{short_name}` "
                f"| {s.total:,} "
                f"| {s.correct:,} "
                f"| {s.empty:,} "
                f"| {s.parse_failure:,} "
                f"| {s.semantic:,} "
                f"| {s.runtime:,} "
                f"| {cov_str} "
                f"| {sem_c_str} "
                f"| {pct_s_str} "
                f"| {pct_sy_str} "
                f"|"
            )

        # Family subtotals
        fam_total   = sum(s.total for s in group)
        fam_correct = sum(s.correct for s in group)
        fam_empty   = sum(s.empty for s in group)
        fam_pf      = sum(s.parse_failure for s in group)
        fam_sem     = sum(s.semantic for s in group)
        fam_run     = sum(s.runtime for s in group)
        fam_det     = sum(s.incorrect_detected for s in group)
        fam_inc     = fam_sem + fam_run
        fam_cov     = fam_det / fam_inc * 100 if fam_inc else None
        fam_sem_det = sum(s.semantic_detected for s in group)
        fam_sem_cov = fam_sem_det / fam_sem * 100 if fam_sem else None
        fam_inc_all = fam_inc + fam_pf
        fam_ps      = fam_sem / fam_inc_all * 100 if fam_inc_all else None
        fam_py      = fam_pf / fam_inc_all * 100 if fam_inc_all else None
        lines.append(
            f"| **Total ({family})** "
            f"| **{fam_total:,}** "
            f"| **{fam_correct:,}** "
            f"| **{fam_empty:,}** "
            f"| **{fam_pf:,}** "
            f"| **{fam_sem:,}** "
            f"| **{fam_run:,}** "
            f"| **{f'{fam_cov:.1f}%' if fam_cov is not None else '—'}** "
            f"| **{f'{fam_sem_cov:.1f}%' if fam_sem_cov is not None else '—'}** "
            f"| **{f'{fam_ps:.1f}%' if fam_ps is not None else '—'}** "
            f"| **{f'{fam_py:.1f}%' if fam_py is not None else '—'}** "
            f"|"
        )
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 3. Coverage by Family")
    lines.append("")
    lines.append("| Family | Levels | Total sessions | Incorrect parseable | Coverage | Semantic coverage |")
    lines.append("|---|---|---|---|---|---|")

    for family in _FAMILY_ORDER:
        group = [s for s in stats if s.family == family]
        if not group:
            continue
        fam_total = sum(s.total for s in group)
        fam_inc   = sum(s.incorrect_parseable for s in group)
        fam_det   = sum(s.incorrect_detected for s in group)
        fam_sem   = sum(s.semantic for s in group)
        fam_sem_d = sum(s.semantic_detected for s in group)
        fam_cov   = fam_det / fam_inc * 100 if fam_inc else None
        fam_sc    = fam_sem_d / fam_sem * 100 if fam_sem else None
        lines.append(
            f"| {family} | {len(group)} "
            f"| {fam_total:,} "
            f"| {fam_inc:,} "
            f"| {f'{fam_cov:.1f}%' if fam_cov is not None else '—'} "
            f"| {f'{fam_sc:.1f}%' if fam_sc is not None else '—'} "
            f"|"
        )

    lines.append(f"| **ALL** | **{len(stats)}** "
                 f"| **{total:,}** "
                 f"| **{inc_parseable:,}** "
                 f"| **{overall_cov:.1f}%** "
                 f"| **{sem_cov:.1f}%** "
                 f"|")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 4. Notes on Undetected Semantic Errors")
    lines.append("")
    lines.append("Undetected errors are cases where `success=False`, the code is parseable,")
    lines.append("and `get_spy_errors` returned an empty list. Common causes:")
    lines.append("")
    lines.append("- **Multiple valid solutions**: some levels accept more than one correct")
    lines.append("  program (the library picks the best-matching solution but the student's")
    lines.append("  code may be a valid alternative not in the solution set).")
    lines.append("- **Equivalent solutions**: a program structurally different from the")
    lines.append("  solution still solves the level visually but ZSS distance > 0 doesn't")
    lines.append("  imply errors (ZSS measures structural difference, not semantic equivalence).")
    lines.append("- **Tutorial levels**: some levels (tutoriel) have no meaningful solution")
    lines.append("  script, producing no annotations.")
    lines.append("- **Bugged + 0-distance**: a program that causes a runtime error but is")
    lines.append("  structurally identical to the solution gets distance=0 (no annotation).")

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"[4/4] Markdown report → {path}")


def write_csv(stats: list[LevelStats], path: str) -> None:
    rows = [s.to_dict() for s in sorted(stats, key=_family_sort_key)]
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"[4/4] CSV report       → {path}")


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    stats = run_study()
    write_markdown(stats, REPORT_MD)
    write_csv(stats, REPORT_CSV)
    print("\nDone.")
