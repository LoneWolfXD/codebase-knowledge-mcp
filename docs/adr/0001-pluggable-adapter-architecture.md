# ADR 0001: Pluggable Adapter Architecture with Automatic Fallback

## Status
Accepted (in place since early versions; adapter loader refactored in
PR #5277, fetch adapter added in PR #6371).

## Context
axios has to make an HTTP request from very different runtimes: a browser
(where `XMLHttpRequest` or the newer `fetch` API is available) and Node.js
(where neither exists and the built-in `http`/`https` modules must be used
instead). The request-dispatch logic — building headers, handling
redirects, timeouts, streaming, progress events — differs substantially
between these environments.

## Decision
Instead of branching on environment inline throughout the codebase, axios
isolates all environment-specific request logic behind a common adapter
interface (`lib/adapters/http.js`, `lib/adapters/xhr.js`,
`lib/adapters/fetch.js`). By the time an adapter is invoked, config has
already been merged with defaults and request transformers/interceptors
have already run — the adapter's only job is "take this config, return a
promise that settles with a response."

`lib/adapters/adapters.js` (rewritten in PR #5277) resolves which adapter
to use, either from an explicit `adapter` option or by trying a default
priority list (`['xhr', 'http', 'fetch']`) and picking the first one
available in the current environment. The `fetch` adapter (added in
PR #6371, axios v1.7.0) was slotted into this same interface specifically
so it could serve as a fallback for environments where neither `XMLHttpRequest`
nor Node's `http` module is available (e.g. some edge/worker runtimes),
without requiring any changes to core request/response handling.

## Consequences
- Adding support for a new runtime means writing one new adapter module,
  not touching core logic.
- Users can override `adapter` per-request for testing (a mock adapter) or
  to force a specific transport.
- The tradeoff is an extra indirection layer and some behavioral drift
  between adapters (e.g. HTTP/2 and rate-limiting options are currently
  http-adapter-only — see README "HTTP/2 support" section) that has to be
  documented explicitly rather than being uniform by construction.
