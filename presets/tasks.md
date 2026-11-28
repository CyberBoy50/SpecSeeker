# Tasks

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

Every task carries a risk level (low / medium / high) and, for high-risk
tasks, a named test gate. A task is done only when its test exists and passes.

- [ ] T1 — Scaffold the project and confirm authorized targets [risk: low] [test: test_init_creates_files]
- [ ] T2 — Implement the core feature against authorized targets only [risk: medium] [test: test_core_feature]
- [ ] T3 — Add input validation on every input boundary [risk: high] [test: test_input_validation]
- [ ] T4 — Add secret handling: placeholders only, no real secrets [risk: high] [test: test_no_real_secrets]
- [ ] T5 — Run all five security gates and record the results [risk: high] [test: test_all_gates]
- [ ] T6 — Write the README, LICENSE, and report [risk: low] [test: test_docs_present]
