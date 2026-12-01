"""Search architecture decision records (ADRs) / design docs for a topic."""

import re
from pathlib import Path

ADR_DIR = Path(__file__).resolve().parent.parent / "target_repo" / "docs" / "adr"

# Strip inline markdown punctuation (backticks, *, _) before matching, so a
# query like "fetch adapter" still matches prose like "the `fetch` adapter"
# where formatting characters would otherwise break a plain substring match.
_MD_PUNCT_RE = re.compile(r"[`*_]")


def _normalize(text: str) -> str:
    return " ".join(_MD_PUNCT_RE.sub(" ", text.lower()).split())


def explain_architecture_decision_impl(topic: str) -> str:
    if not ADR_DIR.exists():
        return "No ADR directory found in target repo (expected docs/adr/)."

    query = _normalize(topic)
    hits = []
    for md_file in sorted(ADR_DIR.glob("*.md")):
        text = md_file.read_text(errors="ignore")
        normalized = _normalize(text)
        if query not in normalized and query not in md_file.stem.lower():
            continue

        # Prefer excerpting the matching paragraph(s) for context.
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        matches = [p for p in paragraphs if query in _normalize(p)]
        if matches:
            excerpt = "\n\n".join(matches[:2])
        else:
            lines = text.splitlines()
            excerpt = lines[0] if lines else ""
        hits.append(f"### {md_file.name}\n{excerpt}")

    if not hits:
        return f"No ADRs found mentioning '{topic}'."

    return "\n\n".join(hits)
