# ADR 0003: Retry Strategy for External Service Calls

## Status
Accepted

## Context
The auth service originally retried failed identity-provider calls 3 times
with no delay. During a partial IdP outage (see incident 2024-11-03), this
caused a retry storm that made the outage worse.

## Decision
Use exponential backoff with jitter (base 200ms, max 3 attempts, max delay
5s) instead of fixed-interval retries. A circuit breaker trips after 5
consecutive failures within a 30s window and stays open for 60s.

## Consequences
- Slightly higher latency on transient single failures.
- Much better behavior under sustained upstream outages.
- Requires monitoring on circuit-breaker open/close events.
