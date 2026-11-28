# SpecSeeker

Spec-driven development with a security constitution and security gates.

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

## What it is

SpecSeeker takes the spec-driven development workflow — write a **spec**,
make a **plan**, break it into **tasks**, then **implement** — and adds the
security process that the original concept does not have: a security
constitution every project must follow, and five automated security gates
that run over your spec, plan, and tasks before anything is marked done.

It is a single-file Python 3 CLI with no third-party dependencies.

## Install

Just Python 3 (3.8 or newer). No packages to install, no build step.

```bash
git clone https://github.com/CyberBoy50/SpecSeeker.git
cd SpecSeeker
python3 specseeker.py --help
```

Or copy `specseeker.py` and the `presets/` folder anywhere and run it
directly.

## Usage

### 1. Scaffold a project

```bash
python3 specseeker.py init my-lab-project
```

Creates in `my-lab-project/`:

| File | Contents |
| ---- | -------- |
| `constitution.md` | The security constitution (authorized targets, input validation, secret handling, least privilege, test-before-done, auditability) |
| `spec.md` | Spec template (goal, authorized targets, non-targets, data handled) |
| `plan.md` | Plan template (phases, risks, decisions) |
| `tasks.md` | Task template (risk-tagged tasks with test gates) |

### 2. Validate the spec

```bash
cd my-lab-project
python3 ../specseeker.py specify
```

Checks that `spec.md` contains the required sections — **goal**,
**authorized targets**, **non-targets**, **data handled** — and that none
of them is empty. Exit code 0 on pass, 1 on fail.

### 3. Break the spec into tasks

```bash
python3 ../specseeker.py plan
```

Reads the requirements from `spec.md` and writes `tasks.md`. Every task
is tagged with a risk level — `low`, `medium`, or `high` — and given a
named test gate. Security, secret, auth, and deployment work is tagged
`high`; input, network, and data work is `medium`; the rest is `low`.

### 4. Run the security gates

```bash
python3 ../specseeker.py gates
```

Reports pass/fail per gate:

1. **Authorized-targets-only declaration present** — the spec names its
   authorized targets explicitly.
2. **Input-validation requirement present** — input validation is required
   somewhere in spec/plan/tasks.
3. **Secret-handling rule present** — a rule for secrets (placeholders
   only, no real secrets) exists.
4. **Every high-risk task has a test gate** — no high-risk task without a
   named `[test: ...]`.
5. **No forbidden target patterns** — no production systems or
   real-company domains listed as authorized targets.

Exit code 0 when all five pass, 1 otherwise.

### 5. Implement — test before done

```bash
python3 ../specseeker.py implement
python3 ../specseeker.py implement --mark T1
```

Prints a progress report: done / ready / blocked. A task is **blocked**
when it has no test gate, or when its named test does not exist in the
project's test files. `--mark T1` marks a task done only if its test
exists; otherwise it refuses and explains why.

## Example session

```bash
$ python3 specseeker.py init lab-scanner
SpecSeeker 1.0.0: project scaffolded in lab-scanner
  created lab-scanner/constitution.md
  created lab-scanner/spec.md
  created lab-scanner/plan.md
  created lab-scanner/tasks.md

$ cd lab-scanner && python3 ../specseeker.py specify
spec validation PASSED for spec.md

$ python3 ../specseeker.py gates
[PASS] 1. authorized-targets-only declaration present
[PASS] 2. input-validation requirement present
[PASS] 3. secret-handling rule present
[PASS] 4. every high-risk task has a test gate
[PASS] 5. no forbidden target patterns listed as targets
Security gates: 5/5 passed
```

## Comparison with spec-kit

SpecSeeker is an **upgrade of the concept** behind
[spec-kit](https://github.com/github/spec-kit) by GitHub (MIT, 152,626
stars) — spec-driven development: spec → plan → tasks → implement.

| Feature | spec-kit | SpecSeeker |
| ------- | -------- | ---------- |
| Spec → plan → tasks → implement | Yes | Yes |
| Security constitution | No | Yes — bundled, copied into every project |
| Required spec sections (targets, non-targets, data) | No | Yes — validated by `specify` |
| Risk-tagged tasks | No | Yes — low/medium/high on every task |
| Automated security gates | No | Yes — 5 gates, pass/fail per gate |
| Test-before-done enforcement | No | Yes — `implement` blocks tasks without a test |
| Forbidden-target detection | No | Yes — production / real-company domains flagged |
| Dependencies | Varies | None — pure Python 3 stdlib |

## What is new in SpecSeeker

- **Security constitution** (`constitution.md`): six rules — authorized
  targets only, input validation, secret handling, least privilege, test
  before done, auditability — shipped with every scaffolded project.
- **Five security gates** that run automatically and report per-gate
  pass/fail with an explanation.
- **Risk tagging** on every planned task, with high-risk tasks forced to
  name a test gate.
- **Test-before-done checklist**: `implement` refuses to mark a task done
  until its test exists.
- **Forbidden-target detection**: production systems and real-company
  domains listed as targets fail gate 5.
- **Zero dependencies**: one Python file, standard library only.

## Disclaimer

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

SpecSeeker is a planning and process tool. It does not scan, probe, or
attack anything. Any project built with it must still only target systems
you own or have written permission to test.

## Remaining limits

- Gates are **text checks, not proof**: they verify that the required
  declarations exist in your files, not that the finished code actually
  follows them. A project can pass all five gates and still be insecure.
- The forbidden-target check is **pattern-based**: it catches common
  public domains and the word "production", but a cleverly disguised
  target (an IP address, a URL shortener, a typo'd domain) will slip past.
- Risk tagging is a **heuristic**: it guesses risk from requirement
  wording. Review and correct the tags by hand — the CLI never knows your
  real threat model.
- `implement` checks that a named test **exists** in the project's test
  files; it does not run the test, so a failing test can still be marked
  done if it exists. Run your test suite separately.
- No multi-user or team workflow: no review approvals, no audit log file,
  no CI integration yet.
- English only: templates and messages are not localized.

## License

MIT — see [LICENSE](LICENSE). Copyright 2026 Jahanzaib Yousaf.

## Credit

SpecSeeker upgrades the spec-driven development concept behind
**spec-kit** by **GitHub** — https://github.com/github/spec-kit (MIT).
All code in this repository is original, written from the concept only;
no code or text was copied from the original project.
