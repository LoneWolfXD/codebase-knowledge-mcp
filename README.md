# codebase-knowledge-mcp

An MCP server that gives Claude Code access to a codebase's **institutional
knowledge** — git history, code ownership, past incidents, and architecture
decisions — so it can answer questions with real evidence instead of
guessing from source code alone.

## The problem

Ask a plain LLM-with-file-access "why does this service retry three times
instead of using a circuit breaker?" and it will guess from the code. Ask it
"who should review this change?" and it can't answer at all — that
information doesn't live in the file. This server exposes the sources that
actually contain those answers as MCP tools.

## Tools exposed

| Tool | What it does |
|---|---|
| `get_file_history(path)` | Summarizes git log for a file: recent commits, authors, messages |
| `get_ownership(path)` | Resolves CODEOWNERS-style ownership for a file/directory |
| `find_related_incidents(path_or_module)` | Searches a postmortem/incident log for past issues |
| `explain_architecture_decision(topic)` | Searches ADRs for the reasoning behind a design choice |
| `get_test_coverage(path)` | Reports coverage % and uncovered lines for a file |

## Architecture

```
Claude Code
    │  (MCP protocol)
    ▼
server.py (FastMCP)
    ├── git_tools.py   → git log/blame on target_repo/
    ├── ownership.py   → target_repo/CODEOWNERS
    ├── incidents.py   → data/incidents.json
    ├── adr.py         → target_repo/docs/adr/*.md
    └── coverage.py    → target_repo/coverage.json
```

`target_repo/` is a placeholder — point it (via symlink/junction or by
editing the paths in each tool module) at any real git repo you want to
query. `data/incidents.json` now holds real axios incidents (see
"Validated against a real repo" below); the original fabricated demo data
is preserved in `data/sample_target_repo/` for reference.

## Setup

```bash
pip install -r requirements.txt

# Point target_repo at a real repo. On Windows, `ln -s` on a directory can
# silently create a static copy instead of a live link (bit us during
# validation) — use a real junction instead:
#   New-Item -ItemType Junction -Path target_repo -Target C:\path\to\real\repo
# On macOS/Linux, a normal symlink is fine:
#   ln -s /path/to/your/repo target_repo

# Test it standalone with the MCP inspector
mcp dev src/server.py

# Or register it with Claude Code
claude mcp add codebase-knowledge -- python src/server.py
```

Then in Claude Code:
> "Who owns lib/adapters/http.js, i.e. who should review a PR touching it?"
> "Has this file had any past security incidents I should know about before changing it?"

## Validated against a real repo: axios/axios

`target_repo` is a live junction into a full clone of
[`axios/axios`](https://github.com/axios/axios) (2,192 commits).
`data/incidents.json` holds 9 real security incidents pulled from axios's
actual git history (SSRF, CSRF/XSRF leakage, ReDoS, and three rounds of
prototype-pollution hardening), each with a verified real commit hash —
not synthesized. Two ADRs in `target_repo/docs/adr/` document real design
decisions (the pluggable adapter architecture, and the
guard-with-`hasOwnProperty` pattern) grounded in real PRs.

### The 15-question comparison

15 onboarding-style questions about axios, each answered twice via the
Claude Code CLI (`claude -p`) from a clean session: once with **only**
`Read`/`Glob`/`Grep`/`Bash` (`--strict-mcp-config`, no MCP servers), once
with `codebase-knowledge` attached. 30 real, independent runs.

|  | Baseline (no MCP) | With MCP tools |
|---|---|---|
| Avg. turns per answer | 19.0 (6–36) | 3.2 (3–5) |
| Total turns (15 questions) | 285 | 48 |
| Total cost (Sonnet 5, this run) | $6.00 | $1.06 |

**The honest finding, not the one I expected going in:** axios happens to
ship an unusually thorough `THREATMODEL.md`, `SECURITY.md`, and `AGENTS.md`
in the real repo — so the **baseline** (plain file access, no MCP) turned
out to be *very* well-grounded too. It read those docs directly, cited real
commit hashes, and in several runs independently surfaced a genuinely
interesting live finding I hadn't planted: that the CVE-2024-39338 SSRF fix
in `lib/helpers/isAbsoluteURL.js` (commit `07a661a2`) was reverted the same
day by a later commit whose message claims to *fix* the same CVE
(`6b6b605e`) — verified real against the actual repo (see `git show
6b6b605e`). That's a legitimately good catch from exhaustive exploration
that the narrower MCP tools, scoped to a curated incident log, did not
surface on their own.

So the delta here isn't "grounded vs. guessing" — in a repo this
well-documented, plain Claude Code mostly doesn't guess either. The
delta that **is** real and measured:

- **~83% fewer turns, ~6x cheaper**, for the same or better grounding —
  because the MCP tools hand back the one relevant fact directly instead
  of re-deriving it from scratch every time.
- **Answers stay scoped to the question asked.** Every baseline run, when
  asked one specific question, proactively explored and answered a dozen
  *other* unrelated axios questions in the same response (all real and
  cited, but a wall of text) — an artifact of exhaustive exploration with
  no tool to say "here's the one relevant fact, stop." MCP-tool answers
  are consistently 3–5 sentences, directly on-topic.
- **Access to institutional knowledge that genuinely isn't in the repo.**
  `data/incidents.json` — the curated incident log — lives outside
  `target_repo` entirely. A session scoped to just the target repo (the
  realistic new-hire setup) cannot see it at all without the tool; a
  session that happens to have the wrapping project open could `Read` it
  directly, but wouldn't know to look for it unprompted. In a typical repo
  *without* axios's exceptional self-documentation, this gap would be far
  larger than what the turn/cost numbers alone suggest.

### Resume bullet

> Built an MCP server exposing a codebase's git history, ownership, and a
> curated incident log as tools for Claude Code; validated against a real
> 2,200-commit open-source repo (axios) on 15 onboarding questions,
> reducing average turns-per-answer by 83% (19.0 → 3.2) and cost by ~6x
> versus plain file access, while keeping answers scoped and commit-cited
> instead of open-ended exploration.

### Example: a good head-to-head pair

**Q: "Are there any known past security incidents involving the HTTP adapter?"**

- **Baseline** (6 turns, ~800 words): a full table of 5 incidents pulled
  from `THREATMODEL.md`, `CHANGELOG.md`, and `git log`, correctly caveated
  that a couple of the cited CVE/advisory IDs couldn't be independently
  verified against public databases from inside the sandbox.
- **With MCP** (4 turns, ~180 words): *"Yes — querying the incident log for
  `lib/adapters/http.js` turned up three past security incidents… [2020-11-24
  SSRF via crafted redirect… PR #3410, commit `c7329fef…`] … [2025-09-10
  CVE-2025-58754… PR #7011, commit `945435fc…`] … [2026-05-25 SSRF via
  unguarded socketPath… PR #10901, commit `140a1794…`]"* — three commits,
  three PR numbers, no filler.

Both are real and correct. The MCP version is the one you'd actually want
during a code review.

## Known limitations / bugs found and fixed along the way

Building the harness for the 15-question comparison surfaced real bugs —
worth listing since they're the actual engineering content of this project,
not just the demo:

- **`ownership.py`** only checked `target_repo/CODEOWNERS`; real repos
  (axios included) keep it at `.github/CODEOWNERS` or `docs/CODEOWNERS`.
  Fixed to check all three, matching GitHub's own resolution order.
- **`adr.py`** matched queries via plain substring on raw text, so a
  multi-word query silently failed whenever the phrase was split across a
  wrapped markdown line, or had a markdown backtick/asterisk between the
  words (e.g. `` `fetch` adapter ``). Fixed by matching on
  whitespace-and-punctuation-normalized text.
- **`git_tools.py`** hung indefinitely (not just slow — 5+ minutes,
  confirmed) when `get_file_history` was invoked through the MCP stdio
  transport specifically (worked fine called directly). Root cause: `git`
  was inheriting a problematic stdin handle through the
  Claude-CLI → Python → git spawn chain and blocking on it. Fixed by
  passing `stdin=subprocess.DEVNULL` and a 15s subprocess timeout.
- **Headless automation reliability (not a bug in this server):** running
  `claude -p` non-interactively, the model would sometimes call
  `ToolSearch` to load a deferred MCP tool's schema and then answer as if
  it had already called the tool — fabricating a plausible-but-wrong
  result instead of actually invoking it. Caught by inspecting the raw
  `--output-format stream-json` tool-call trace for one answer and
  cross-checking it against ground truth. Worked around by explicitly
  instructing the prompt to invoke the tool, not just search for it, and
  by keeping each automated question scoped to one specific tool call.
  This only showed up in scripted single-shot mode — the interactive CLI
  session (a human actually chatting) reliably called tools correctly.

## Next steps

- [x] Point `target_repo` at a real repo (axios/axios) — see above; use a
      Windows junction, not `ln -s`, if you're on Windows.
- [x] Replace `data/incidents.json` with real postmortems from that repo's
      actual history (9 entries, real commit hashes, verified).
- [x] Run the 15-question validation and record the before/after table
      above.
- [ ] Generate `target_repo/coverage.json` and wire up `get_test_coverage`
      (skipped here — axios uses vitest/istanbul, whose coverage JSON
      schema doesn't match what `coverage.py` expects; would need a small
      format-conversion step).
- [ ] Consider adding a `search_docs(query)` tool — axios's own
      `THREATMODEL.md`/`AGENTS.md` turned out to contain a lot of what
      `find_related_incidents`/`explain_architecture_decision` are for,
      which is itself a finding worth having a tool for.
