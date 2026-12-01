# ADR 0002: Guard Config/Object Reads with hasOwnProperty, Not Truthiness

## Status
Accepted, applied incrementally as an evolving hardening pattern
(PR #6167, PR #7413, PR #10901, and related commits in
`lib/helpers/formDataToJSON.js` and `lib/adapters/http.js`).

## Context
Several real incidents in this repo trace back to the same root cause:
prototype pollution reached through a config or object property read with
a plain truthy/falsy check
(`if (obj[key])`) rather than checking whether `key` is the object's *own*
property. In JavaScript, a plain object read walks the prototype chain, so
if `Object.prototype` has been polluted — by a crafted FormData/JSON
payload elsewhere in the app, or by another vulnerable dependency — an
attacker-influenced value can be read back out of what looks like a
trusted config object. This has been exploited in this codebase to
redirect requests to unintended hosts (SSRF) and to write attacker data
back onto `Object.prototype` itself.

Concretely:
- `formDataToJSON` originally only blocked the literal `__proto__` key
  segment (PR #6167), but PR #7413 found that if the prototype was
  *already* polluted by something else, a falsy check in `buildPath`
  would still traverse into and mutate the inherited object.
- The `http` adapter's handling of `config.socketPath` (PR #10901) had the
  same shape of bug: an unguarded read could be redirected via a polluted
  prototype to an attacker-chosen Unix socket.

## Decision
Anywhere axios reads a property off a config object (or builds one from
user-controlled input, like FormData field names) that will influence
request behavior, use an explicit `hasOwnProperty`-style guard
(`hasOwnProp` helper) instead of a truthy check or a plain `in`/property
read. This is treated as a standing rule for new code that touches
`config` objects or does path-based object construction, not a one-off
patch — see `find_related_incidents` for the ongoing list of fixes under
this pattern.

## Consequences
- Slightly more verbose reads (`hasOwnProp(config, 'socketPath') &&
  config.socketPath` instead of `config.socketPath`) in security-sensitive
  paths.
- Each fix under this pattern is "defense-in-depth" — it doesn't assume
  the prototype is clean, it assumes it might already be polluted by
  something else and refuses to trust inherited values regardless.
- New adapters or config-consuming helpers should follow the same
  guard pattern by default rather than reintroducing plain property reads.
