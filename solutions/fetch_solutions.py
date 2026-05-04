"""
fetch_solutions.py
==================
Fetch and cache SPY level XML files from the public game server.

The author confirmed that level paths from the LRS (e.g.
"levels/blocklymaze/niveau06.xml") can be prefixed with the v2 base URL
after capitalising the first letter of each path segment:

    levels/blocklymaze/niveau06.xml
    → https://spy.lip6.fr/v2/StreamingAssets/Levels/BlocklyMaze/Niveau06.xml

The capitalisation rule: split on "/" and apply str.capitalize() to each part.
This matches the author's example (Tutoriel → Tutoriel, blocklymaze → Blocklymaze).

Functions
─────────
fetch_solution(level_path, cache_dir, session)  → xml_text or None
fetch_all_solutions(level_paths, cache_dir)      → {level_path: xml_text}
xml_script_to_text(xml_text)                     → list[str]  (solution texts)
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import requests

BASE_URL = "https://spy.lip6.fr/v2/StreamingAssets"
_DEFAULT_CACHE = "data/solutions_cache"


def _level_path_to_url(level_path: str) -> str:
    """
    Convert a lowercase LRS level path to its capitalised URL.

    "levels/blocklymaze/niveau06.xml"
        → "https://spy.lip6.fr/v2/StreamingAssets/Levels/BlocklyMaze/Niveau06.xml"
    """
    parts = level_path.strip().split("/")
    capitalised = "/".join(p.capitalize() for p in parts)
    return f"{BASE_URL}/{capitalised}"


def _cache_path(level_path: str, cache_dir: str) -> Path:
    safe_name = level_path.replace("/", "__").replace("\\", "__")
    return Path(cache_dir) / safe_name


def fetch_solution(
    level_path: str,
    cache_dir: str = _DEFAULT_CACHE,
    session: requests.Session | None = None,
    timeout: int = 10,
    retry_delay: float = 1.0,
) -> str | None:
    """
    Return the XML text for a level, using a local cache when available.

    Parameters
    ----------
    level_path  : str   e.g. "levels/blocklymaze/niveau06.xml"
    cache_dir   : str   directory where downloaded XMLs are stored
    session     : requests.Session  (shared session for connection pooling)
    timeout     : int   HTTP timeout in seconds
    retry_delay : float seconds to wait before a single retry on failure

    Returns
    -------
    str   XML content, or None if the level could not be fetched.
    """
    cache_file = _cache_path(level_path, cache_dir)
    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")

    os.makedirs(cache_dir, exist_ok=True)
    url = _level_path_to_url(level_path)
    requester = session or requests

    for attempt in range(2):
        try:
            resp = requester.get(url, timeout=timeout)
            if resp.status_code == 200:
                xml_text = resp.text
                cache_file.write_text(xml_text, encoding="utf-8")
                return xml_text
            if resp.status_code == 404:
                return None   # level not in v2
        except requests.RequestException:
            pass
        if attempt == 0:
            time.sleep(retry_delay)

    return None


def fetch_all_solutions(
    level_paths: list[str],
    cache_dir: str = _DEFAULT_CACHE,
    delay_between: float = 0.2,
    verbose: bool = True,
) -> dict[str, str | None]:
    """
    Fetch XML for every unique level path.

    Parameters
    ----------
    level_paths    : list[str]  unique level path strings from the dataset
    cache_dir      : str        local cache directory
    delay_between  : float      polite delay between uncached HTTP requests (s)
    verbose        : bool       print progress

    Returns
    -------
    dict {level_path → xml_text_or_None}
    """
    unique_paths = list(dict.fromkeys(level_paths))   # preserve order, deduplicate
    results: dict[str, str | None] = {}

    with requests.Session() as session:
        for i, path in enumerate(unique_paths):
            cached = _cache_path(path, cache_dir).exists()
            xml = fetch_solution(path, cache_dir=cache_dir, session=session)
            results[path] = xml

            if verbose:
                status = "cached" if cached else ("ok" if xml else "NOT FOUND")
                print(f"[{i+1}/{len(unique_paths)}] {path}  [{status}]")

            if not cached:
                time.sleep(delay_between)   # be polite to the server

    found = sum(1 for v in results.values() if v is not None)
    if verbose:
        print(f"\nFetched {found}/{len(unique_paths)} solutions.")
    return results


def xml_script_to_text(xml_text: str) -> list[str]:
    """
    Extract the raw text serialisation of solution scripts from an XML level
    file.  Useful for quick inspection; error detection uses the parsed AST.

    Returns a list of script body text strings (one per solution script).
    This is NOT the same as student code text — it converts the XML <script>
    element content back to a human-readable form for debugging.
    """
    from xml.etree import ElementTree as ET
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    results = []
    for script_el in root.findall("script"):
        stype = script_el.get("type", "3")
        if stype not in {"0", "4"}:
            continue
        name = script_el.get("outputLine", "script")
        body_text = _el_to_text(script_el, indent=0)
        results.append(f"{name} {{\n{body_text}}}")
    return results


def _el_to_text(el, indent: int) -> str:
    pad = "  " * indent
    tag = el.tag.lower()
    out = ""

    if tag == "action":
        atype = el.get("type", "").lower()
        out += f"{pad}{atype};\n"

    elif tag == "for":
        nb = el.get("nbFor", "?")
        out += f"{pad}repeat ({nb}) {{\n"
        for child in el:
            out += _el_to_text(child, indent + 1)
        out += f"{pad}}}\n"

    elif tag == "if":
        cond = el.find("condition")
        cont = el.find("container")
        cond_str = _cond_to_text(cond.find("*") if cond is not None and len(cond) else None)
        out += f"{pad}if ({cond_str}) {{\n"
        if cont is not None:
            for child in cont:
                out += _el_to_text(child, indent + 1)
        out += f"{pad}}}\n"

    elif tag == "ifelse":
        cond     = el.find("condition")
        then_el  = el.find("thenContainer")
        else_el  = el.find("elseContainer")
        cond_str = _cond_to_text(cond.find("*") if cond is not None and len(cond) else None)
        out += f"{pad}if ({cond_str}) {{\n"
        if then_el is not None:
            for child in then_el:
                out += _el_to_text(child, indent + 1)
        out += f"{pad}}} else {{\n"
        if else_el is not None:
            for child in else_el:
                out += _el_to_text(child, indent + 1)
        out += f"{pad}}}\n"

    elif tag == "while":
        cond = el.find("condition")
        cont = el.find("container")
        cond_str = _cond_to_text(cond.find("*") if cond is not None and len(cond) else None)
        out += f"{pad}while ({cond_str}) {{\n"
        if cont is not None:
            for child in cont:
                out += _el_to_text(child, indent + 1)
        out += f"{pad}}}\n"

    elif tag == "forever":
        out += f"{pad}forever {{\n"
        for child in el:
            out += _el_to_text(child, indent + 1)
        out += f"{pad}}}\n"

    elif tag == "script":
        for child in el:
            out += _el_to_text(child, indent)

    return out


def _cond_to_text(el) -> str:
    if el is None:
        return "?"
    tag = el.tag.lower()
    if tag == "captor":
        return el.get("type", "?").lower()
    if tag == "not":
        inner = el.find("*")
        return f"not ({_cond_to_text(inner)})"
    if tag in ("and", "or"):
        left_el  = el.find("conditionLeft")
        right_el = el.find("conditionRight")
        left  = _cond_to_text(left_el.find("*")  if left_el  is not None else None)
        right = _cond_to_text(right_el.find("*") if right_el is not None else None)
        return f"({left}) {tag} ({right})"
    return "?"
