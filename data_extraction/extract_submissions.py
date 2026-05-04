"""
extract_submissions.py
======================
Build structured student trajectories from the SPY LRS event data.

Input
-----
SPY_players_data_SolutionCleaned.joblib  — {player_id: DataFrame} of raw LRS events
SPY_profils_normalized.csv               — student/teacher profiles

Output format
-------------
A dict  {student_id → {level_path → [Submission, ...]}}
where each Submission is a dataclass with:

    student_id   str     player identifier
    level        str     level file path (lowercase, e.g. "levels/blocklymaze/niveau06.xml")
    nb_attempt   int     1-based attempt index for this (student, level) pair
    student_code str     the last executed program text in this session (empty string if none)
    all_codes    list    all program texts executed during the session, in order
    success      bool    True if the session ended with a successful completed event
    bugged       bool    True if any bugged event occurred in the session
    n_executions int     number of executed events in the session
    timestamp    str     ISO-8601 timestamp of the session start (launched event)

Saved to
--------
data/student_trajectories.joblib
data/student_trajectories_flat.csv  (flat DataFrame for quick inspection)
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field, asdict
from typing import Optional

import joblib
import pandas as pd
from tqdm import tqdm


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Submission:
    student_id: str
    level: str
    nb_attempt: int
    student_code: str
    all_codes: list = field(default_factory=list)
    success: bool = False
    bugged: bool = False
    n_executions: int = 0
    timestamp: Optional[str] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["all_codes"] = list(d["all_codes"])
        return d


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_student_trajectories(
    players_path: str,
    profiles_path: str,
    output_dir: str = "data",
    save: bool = True,
) -> dict:
    """
    Parse raw LRS events and build per-student exercise trajectories.

    Parameters
    ----------
    players_path : str
        Path to SPY_players_data_SolutionCleaned.joblib.
    profiles_path : str
        Path to SPY_profils_normalized.csv (filters out teachers).
    output_dir : str
        Directory where output files are written.
    save : bool
        Whether to persist results to disk.

    Returns
    -------
    dict  {student_id → {level_path → [Submission, ...]}}
    """
    import os

    players_data = joblib.load(players_path)
    profiles = pd.read_csv(profiles_path)

    profiles["ID"] = profiles["ID"].astype(str).str.upper().str.strip()
    teacher_ids = set(
        profiles.loc[profiles["IsTeacher"].fillna(0).astype(int) == 1, "ID"]
    )

    trajectories: dict[str, dict[str, list[Submission]]] = {}
    skipped_teachers = 0
    total_sessions = 0
    skipped_sessions = 0

    for player_id, df in tqdm(players_data.items(), desc="Extracting trajectories"):
        player_id = str(player_id).upper().strip()

        if player_id in teacher_ids:
            skipped_teachers += 1
            continue

        attempt_counter: dict[str, int] = {}
        student_levels: dict[str, list[Submission]] = {}

        sessions, n_skipped = _extract_sessions(df, player_id, attempt_counter)
        skipped_sessions += n_skipped
        total_sessions += len(sessions)

        for sub in sessions:
            student_levels.setdefault(sub.level, []).append(sub)

        if student_levels:
            trajectories[player_id] = student_levels

    print(
        f"[extract] {len(players_data)} players → {len(trajectories)} students "
        f"({skipped_teachers} teachers filtered)"
    )
    print(
        f"[extract] {total_sessions} valid sessions, {skipped_sessions} skipped "
        f"(no launched/exited pair or no code executed)"
    )

    if save:
        os.makedirs(output_dir, exist_ok=True)
        traj_path = os.path.join(output_dir, "student_trajectories.joblib")
        joblib.dump(trajectories, traj_path)
        print(f"[extract] Saved trajectories → {traj_path}")

        flat_path = os.path.join(output_dir, "student_trajectories_flat.csv")
        flat_df = _to_flat_dataframe(trajectories)
        flat_df.to_csv(flat_path, index=False)
        print(f"[extract] Saved flat CSV     → {flat_path}  ({len(flat_df)} rows)")

    return trajectories


def load_trajectories(path: str = "data/student_trajectories.joblib") -> dict:
    """Load a previously saved trajectory dict."""
    return joblib.load(path)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalise_level(raw) -> str:
    if pd.isna(raw):
        return ""
    return str(raw).strip().lower()


def _extract_sessions(
    df: pd.DataFrame,
    player_id: str,
    attempt_counter: dict,
) -> tuple[list[Submission], int]:
    """
    Walk one player's event stream and extract one Submission per play session.

    A session is bounded by a 'launched' (ObjectId='level') event and the next
    'exited' (ObjectId='level') event referencing the same level path. Sessions
    with no executed event (no code) are kept but flagged with empty codes.

    Returns (submissions, n_skipped_sessions).
    """
    df = df.copy()
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], format="mixed", utc=True)
    df = df.sort_values("Timestamp").reset_index(drop=True)

    submissions: list[Submission] = []
    n_skipped = 0

    in_session = False
    current_level = ""
    session_start_ts: Optional[pd.Timestamp] = None
    session_codes: list[str] = []
    session_success = False
    session_bugged = False

    for _, row in df.iterrows():
        verb = str(row["Verb"])
        obj_id = str(row["ObjectId"]) if pd.notna(row["ObjectId"]) else ""

        if verb == "launched" and obj_id == "level":
            if in_session:
                # Previous session had no matching exited — commit it anyway
                sub = _build_submission(
                    player_id, current_level, session_start_ts,
                    session_codes, session_success, session_bugged,
                    attempt_counter,
                )
                if sub is not None:
                    submissions.append(sub)
                else:
                    n_skipped += 1

            current_level = _normalise_level(row["ObjectValue"])
            session_start_ts = row["Timestamp"]
            session_codes = []
            session_success = False
            session_bugged = False
            in_session = bool(current_level)

        elif in_session:
            if verb == "executed" and obj_id == "program":
                code = row["ObjectContent"]
                if pd.notna(code) and str(code).strip():
                    session_codes.append(str(code).strip())

            elif verb == "bugged":
                session_bugged = True

            elif verb == "completed":
                if pd.notna(row["ResultSuccess"]):
                    session_success = bool(row["ResultSuccess"])

            elif verb == "exited" and obj_id == "level":
                exited_level = _normalise_level(row["ObjectValue"])
                if exited_level != current_level and current_level:
                    # Mismatched exited; close anyway (data inconsistency)
                    pass
                sub = _build_submission(
                    player_id, current_level, session_start_ts,
                    session_codes, session_success, session_bugged,
                    attempt_counter,
                )
                if sub is not None:
                    submissions.append(sub)
                else:
                    n_skipped += 1
                in_session = False
                current_level = ""
                session_codes = []
                session_success = False
                session_bugged = False

    # Flush last unclosed session
    if in_session and current_level:
        sub = _build_submission(
            player_id, current_level, session_start_ts,
            session_codes, session_success, session_bugged,
            attempt_counter,
        )
        if sub is not None:
            submissions.append(sub)
        else:
            n_skipped += 1

    return submissions, n_skipped


def _build_submission(
    player_id: str,
    level: str,
    timestamp,
    codes: list[str],
    success: bool,
    bugged: bool,
    attempt_counter: dict,
) -> Optional[Submission]:
    if not level:
        return None

    attempt_counter[level] = attempt_counter.get(level, 0) + 1
    nb_attempt = attempt_counter[level]

    return Submission(
        student_id=player_id,
        level=level,
        nb_attempt=nb_attempt,
        student_code=codes[-1] if codes else "",
        all_codes=list(codes),
        success=success,
        bugged=bugged,
        n_executions=len(codes),
        timestamp=timestamp.isoformat() if timestamp is not None else None,
    )


def _to_flat_dataframe(trajectories: dict) -> pd.DataFrame:
    """Flatten the trajectory dict into a DataFrame (one row per session)."""
    rows = []
    for student_id, levels in trajectories.items():
        for level, submissions in levels.items():
            for sub in submissions:
                row = sub.to_dict()
                row["n_codes"] = len(row.pop("all_codes"))
                rows.append(row)
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(["student_id", "timestamp"]).reset_index(drop=True)
