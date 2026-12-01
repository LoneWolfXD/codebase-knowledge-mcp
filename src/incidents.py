"""Search a local incident/postmortem log for relevant past issues."""

import json
from pathlib import Path

INCIDENTS_PATH = Path(__file__).resolve().parent.parent / "data" / "incidents.json"


def _load_incidents():
    if not INCIDENTS_PATH.exists():
        return []
    return json.loads(INCIDENTS_PATH.read_text())


def find_related_incidents_impl(path_or_module: str) -> str:
    incidents = _load_incidents()
    if not incidents:
        return "No incident log found."

    query = path_or_module.lower()
    matches = [
        inc for inc in incidents
        if query in inc.get("path", "").lower()
        or query in inc.get("module", "").lower()
        or query in inc.get("title", "").lower()
        or any(query in tag.lower() for tag in inc.get("tags", []))
    ]

    if not matches:
        return f"No past incidents found related to '{path_or_module}'."

    lines = [f"Found {len(matches)} related incident(s):"]
    for inc in matches:
        lines.append(
            f"- [{inc.get('date')}] {inc.get('title')} "
            f"(severity: {inc.get('severity')}): {inc.get('summary')}"
        )
        commit = inc.get("commit")
        if commit:
            lines.append(f"  fix commit: {commit}")
    return "\n".join(lines)
