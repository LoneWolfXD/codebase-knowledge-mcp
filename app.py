"""Streamlit demo for codebase-knowledge-mcp.

The real project is an MCP server (stdio) that Claude Code calls. This page
exposes the same tool functions through a web UI so anyone can try them
without installing anything. Demo repo: axios/axios.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
TARGET = ROOT / "target_repo"


@st.cache_resource(show_spinner="First run: cloning axios/axios (about a minute)...")
def ensure_target_repo() -> str:
    """Locally target_repo is a junction to an axios clone. On Streamlit Cloud
    it doesn't exist, so clone it, then add the project's own ADRs."""
    if not TARGET.exists():
        subprocess.run(
            ["git", "clone", "https://github.com/axios/axios.git", str(TARGET)],
            check=True, timeout=300, stdin=subprocess.DEVNULL,
            capture_output=True, text=True,
        )
    adr_dst = TARGET / "docs" / "adr"
    adr_dst.mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "docs" / "adr").glob("*.md"):
        if not (adr_dst / f.name).exists():
            shutil.copy(f, adr_dst / f.name)
    return "ready"


st.set_page_config(page_title="Codebase Knowledge MCP", page_icon="🧠", layout="centered")
st.title("🧠 Codebase Knowledge MCP")
st.caption(
    "An MCP server that gives Claude Code evidence about a codebase: git history, "
    "ownership, past incidents and architecture decisions. This page runs the same "
    "tool functions against **axios/axios**."
)

try:
    ensure_target_repo()
except Exception as e:  # clone failed (network, timeout, ...)
    st.error(f"Could not prepare the demo repo: {e}")
    st.stop()

from git_tools import get_file_history_impl  # noqa: E402
from ownership import get_ownership_impl  # noqa: E402
from incidents import find_related_incidents_impl  # noqa: E402
from adr import explain_architecture_decision_impl  # noqa: E402

TOOLS = {
    "get_file_history": ("File path", "lib/adapters/http.js", "Recent commits and top authors for a file."),
    "get_ownership": ("File or directory path", "lib/adapters/http.js", "Who owns this code (CODEOWNERS)."),
    "find_related_incidents": ("File path, module or keyword", "lib/adapters/http.js", "Past security incidents tied to it."),
    "explain_architecture_decision": ("Topic", "adapter", "Why a design choice was made (ADRs)."),
}

tool = st.selectbox("Tool", list(TOOLS), help="Same names Claude Code sees over MCP.")
label, example, blurb = TOOLS[tool]
st.write(blurb)
query = st.text_input(label, value=example)

max_commits = 10
if tool == "get_file_history":
    max_commits = st.slider("Max commits", 3, 30, 10)

if st.button("Run tool", type="primary") and query.strip():
    q = query.strip()
    with st.spinner("Running..."):
        if tool == "get_file_history":
            out = get_file_history_impl(q, max_commits)
        elif tool == "get_ownership":
            out = get_ownership_impl(q)
        elif tool == "find_related_incidents":
            out = find_related_incidents_impl(q)
        else:
            out = explain_architecture_decision_impl(q)
    st.subheader("Result")
    st.code(out, language="text")

st.divider()
st.markdown(
    "Source and setup: [GitHub repo](https://github.com/LoneWolfXD/codebase-knowledge-mcp). "
    "To use it for real, register it with Claude Code: "
    "`claude mcp add codebase-knowledge -- python src/server.py`."
)
