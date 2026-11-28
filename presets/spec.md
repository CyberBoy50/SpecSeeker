# Specification

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

## Goal

Describe what this project builds or changes, in one or two sentences.

Example: Build a small CLI that scans a local lab web app for missing
security headers and reports the results.

## Authorized Targets

List every system you are allowed to test. You must own each one or hold
written permission to test it.

- `http://localhost:8000` (your own lab app)
- `~/lab/target-app` (your own code, local only)

## Non-Targets

List systems that are explicitly OUT of scope. Never test these.

- Production systems
- Any real-company domain (e.g. example-bank.com)
- Third-party systems you do not own

## Data Handled

Describe the data this project touches and how it is protected.

- Data: lab test data only; no real user data, no real credentials.
- Storage: local files only; no cloud upload.
- Secrets: none — placeholders only (e.g. `API_KEY=PLACEHOLDER`).

## Requirements

- Functional requirement 1
- Functional requirement 2

## Security Requirements

- Input validation: all CLI arguments and file inputs are validated.
- Secret handling: no real secrets in code or docs.
- Output: findings are written to a local report file only.
