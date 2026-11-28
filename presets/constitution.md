# Security Constitution

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

This constitution governs every spec, plan, and task in this project. It is
the security layer that spec-driven development on its own does not provide.

## 1. Authorized Targets Only

- Every spec must name its authorized targets explicitly.
- A target is authorized only if you own it or hold written permission to test it.
- Production systems, real-company domains, and third-party systems you do
  not own are NEVER authorized targets unless written permission exists.
- If a target's authorization is unclear, it is unauthorized until proven otherwise.

## 2. Input Validation

- Every input boundary (CLI arguments, file input, network data, user input)
  must be validated before use.
- Reject malformed input with a clear error; never fail open.
- Never pass unvalidated input to a shell, a database, or a network call.

## 3. Secret Handling

- No real secrets, keys, passwords, or tokens in code, specs, plans, or tasks.
- Use clearly fake placeholders (e.g. `sk_test_PLACEHOLDER`, `password = "REDACTED"`).
- Secrets live in environment variables or a vault, never in files committed
  to version control.
- If a secret is ever written into a file by mistake, rotate it immediately.

## 4. Least Privilege

- Tools run with the minimum permissions needed for the task.
- No destructive action (delete, overwrite, deploy) without an explicit
  confirmation step.
- Prefer read-only checks first; mutate only after review.

## 5. Test Before Done

- No task is marked done until its associated test exists and passes.
- Every high-risk task must name its test gate explicitly.
- A failing test blocks delivery of that task.

## 6. Auditability

- Every change is recorded: who, what, when, and why.
- Gate results are kept with the project so a reviewer can re-run them.
- When in doubt, stop and ask — a paused task is safer than a wrong one.
