"""Parse a coverage.py XML/JSON report for per-file coverage."""

import json
from pathlib import Path

COVERAGE_JSON = Path(__file__).resolve().parent.parent / "target_repo" / "coverage.json"


def get_test_coverage_impl(path: str) -> str:
    if not COVERAGE_JSON.exists():
        return (
            "No coverage.json found. Generate one in the target repo with:\n"
            "  coverage run -m pytest && coverage json"
        )

    data = json.loads(COVERAGE_JSON.read_text())
    files = data.get("files", {})

    match_key = next((k for k in files if k.endswith(path)), None)
    if not match_key:
        return f"No coverage data found for {path}."

    file_data = files[match_key]
    summary = file_data.get("summary", {})
    pct = summary.get("percent_covered", 0)
    missing = file_data.get("missing_lines", [])

    result = [f"Coverage for {path}: {pct:.1f}%"]
    if missing:
        result.append(f"Uncovered lines: {missing[:20]}" + (" ..." if len(missing) > 20 else ""))
    else:
        result.append("Fully covered.")
    return "\n".join(result)
