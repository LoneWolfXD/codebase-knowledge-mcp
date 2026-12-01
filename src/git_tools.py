"""Git-backed tools: file history summarization."""

import os
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent / "target_repo"

# Resolve an absolute path to git up front. When this server is spawned as
# an MCP stdio subprocess (rather than run directly), PATH resolution for
# bare "git" has been observed to be unreliable, so avoid depending on it.
GIT_EXECUTABLE = shutil.which("git") or "git"


def get_file_history_impl(path: str, max_commits: int = 10) -> str:
    full_path = REPO_ROOT / path
    if not full_path.exists():
        return f"No such file in target repo: {path}"

    try:
        result = subprocess.run(
            [
                GIT_EXECUTABLE, "log",
                f"-{max_commits}",
                "--pretty=format:%h | %an | %ad | %s",
                "--date=short",
                "--", path,
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
            env={**os.environ, "GIT_PAGER": "cat", "GIT_TERMINAL_PROMPT": "0"},
            stdin=subprocess.DEVNULL,
            timeout=15,
        )
    except FileNotFoundError:
        return "git log failed: git executable not found on PATH."
    except subprocess.TimeoutExpired:
        return "git log failed: timed out after 15s."
    except subprocess.CalledProcessError as e:
        detail = e.stderr.strip() or e.stdout.strip() or f"exit code {e.returncode}, no output"
        return f"git log failed: {detail}"

    log = result.stdout.strip()
    if not log:
        return f"No commit history found for {path}."

    authors = {}
    for line in log.splitlines():
        parts = line.split(" | ")
        if len(parts) >= 2:
            authors[parts[1]] = authors.get(parts[1], 0) + 1
    top_authors = sorted(authors.items(), key=lambda kv: -kv[1])

    summary = [f"History for {path} (last {max_commits} commits):", log, ""]
    summary.append("Most frequent recent authors: " +
                    ", ".join(f"{name} ({n})" for name, n in top_authors[:3]))
    return "\n".join(summary)
