"""
MCP server exposing codebase institutional knowledge as tools for Claude Code.

Tools:
  - get_file_history(path)       -> git log/blame summary
  - get_ownership(path)          -> resolves CODEOWNERS-style ownership
  - find_related_incidents(path) -> searches a local incident/postmortem log
  - explain_architecture_decision(topic) -> searches ADRs/docs
  - get_test_coverage(path)      -> parses a coverage report

Run with:
    uv run mcp dev src/server.py
or add to Claude Code:
    claude mcp add codebase-knowledge -- python src/server.py
"""

from mcp.server.fastmcp import FastMCP

from git_tools import get_file_history_impl
from ownership import get_ownership_impl
from incidents import find_related_incidents_impl
from coverage import get_test_coverage_impl
from adr import explain_architecture_decision_impl

mcp = FastMCP("codebase-knowledge")


@mcp.tool()
def get_file_history(path: str, max_commits: int = 10) -> str:
    """Summarize git history for a file: recent commits, authors, and
    commit messages. Use this to understand *why* a file looks the way
    it does and who has context on it.

    Args:
        path: Repo-relative file path, e.g. "src/auth/login.py"
        max_commits: How many recent commits to summarize (default 10)
    """
    return get_file_history_impl(path, max_commits)


@mcp.tool()
def get_ownership(path: str) -> str:
    """Resolve code ownership for a file or directory from CODEOWNERS.

    Args:
        path: Repo-relative file or directory path
    """
    return get_ownership_impl(path)


@mcp.tool()
def find_related_incidents(path_or_module: str) -> str:
    """Search the incident/postmortem log for past issues tied to a
    file, module, or keyword. Use this before changing code that has
    caused production issues before.

    Args:
        path_or_module: A file path, module name, or keyword like "auth"
    """
    return find_related_incidents_impl(path_or_module)


@mcp.tool()
def explain_architecture_decision(topic: str) -> str:
    """Search architecture decision records (ADRs) and design docs for
    the reasoning behind a technical choice.

    Args:
        topic: A keyword or short phrase, e.g. "retry strategy", "auth flow"
    """
    return explain_architecture_decision_impl(topic)


@mcp.tool()
def get_test_coverage(path: str) -> str:
    """Report test coverage percentage and uncovered line ranges for a file.

    Args:
        path: Repo-relative file path
    """
    return get_test_coverage_impl(path)


if __name__ == "__main__":
    mcp.run()
