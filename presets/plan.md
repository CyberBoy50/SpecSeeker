# Plan

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

## Overview

How the spec will be implemented, in order. Each phase maps to tasks in
tasks.md, each tagged with a risk level (low / medium / high).

## Phases

### Phase 1 — Setup (risk: low)

- Scaffold the project and confirm the authorized targets list.
- Test gate: `init` creates all template files.

### Phase 2 — Core Build (risk: medium)

- Implement the main feature against the authorized targets only.
- Test gate: unit tests cover the happy path and one failure path.

### Phase 3 — Security Hardening (risk: high)

- Add input validation, secret handling, and the security gates.
- Test gate: every gate has a passing and a failing test case.

## Risks

| Risk | Likelihood | Mitigation |
| ---- | ---------- | ---------- |
| Testing an unauthorized target | Low | Gate 1 + Gate 5 block it |
| Secret leaked into a file | Low | Gate 3 + placeholder-only rule |
| High-risk task shipped untested | Low | Gate 4 + implement checklist |

## Decisions

- Decision 1 and why it was made.
