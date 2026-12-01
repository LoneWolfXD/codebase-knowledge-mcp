"""CODEOWNERS-style ownership resolution."""

import fnmatch
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent / "target_repo"

# GitHub resolves CODEOWNERS from any of these locations, in this order.
CODEOWNERS_CANDIDATES = [
    REPO_ROOT / "CODEOWNERS",
    REPO_ROOT / ".github" / "CODEOWNERS",
    REPO_ROOT / "docs" / "CODEOWNERS",
]


def _find_codeowners_path():
    for candidate in CODEOWNERS_CANDIDATES:
        if candidate.exists():
            return candidate
    return None


def _load_codeowners():
    rules = []
    codeowners_path = _find_codeowners_path()
    if codeowners_path is None:
        return rules
    for line in codeowners_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            pattern, owners = parts[0], parts[1:]
            rules.append((pattern, owners))
    return rules


def get_ownership_impl(path: str) -> str:
    rules = _load_codeowners()
    if not rules:
        return "No CODEOWNERS file found in target repo."

    # CODEOWNERS: last matching pattern wins
    match = None
    for pattern, owners in rules:
        p = pattern.lstrip("/")
        if fnmatch.fnmatch(path, p) or fnmatch.fnmatch(path, p + "*") or path.startswith(p.rstrip("*")):
            match = (pattern, owners)

    if not match:
        return f"No CODEOWNERS rule matches {path}."

    pattern, owners = match
    return f"{path} is owned by {', '.join(owners)} (matched rule: {pattern})"
