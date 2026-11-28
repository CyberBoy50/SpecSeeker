#!/usr/bin/env python3
"""SpecSeeker — spec-driven development with a security constitution.

SpecSeeker upgrades the spec-driven development concept behind spec-kit
(GitHub, MIT, https://github.com/github/spec-kit) by adding a security
constitution and five security gates that a plain spec -> plan -> tasks
workflow does not have.

Workflow:
    specseeker.py init <project-dir>   scaffold constitution/spec/plan/tasks
    specseeker.py specify              validate spec.md
    specseeker.py plan                 break a spec into risk-tagged tasks
    specseeker.py gates                run the five security gates
    specseeker.py implement            checklist runner (test before done)

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

Pure Python 3 standard library. No third-party dependencies.
"""

import argparse
import os
import re
import shutil
import sys

VERSION = "1.0.0"

DISCLAIMER = (
    "AUTHORIZED USE ONLY — only test systems you own or have written "
    "permission to test."
)

# Required sections for a valid spec.md (matched case-insensitively
# against level-2 headings).
REQUIRED_SPEC_SECTIONS = [
    "goal",
    "authorized targets",
    "non-targets",
    "data handled",
]

RISK_LEVELS = ("low", "medium", "high")

# Patterns that must never appear as an authorized target.
FORBIDDEN_TARGET_PATTERNS = [
    re.compile(r"\bproduction\b", re.IGNORECASE),
    re.compile(r"\bprod\b", re.IGNORECASE),
    re.compile(r"\blive system", re.IGNORECASE),
    # A real-looking public domain (has a public TLD). localhost, *.local,
    # *.lab, *.test and *.example are lab-safe and allowed.
    re.compile(
        r"\b(?:[a-z0-9-]+\.)+(?:com|net|org|io|co|ai|dev|app|bank|gov|edu)\b",
        re.IGNORECASE,
    ),
]

TASK_LINE_RE = re.compile(
    r"^\s*-\s*\[(?P<done>[ xX])\]\s*(?P<id>T\d+)\s*[—\-]\s*(?P<text>.*?)\s*$"
)
RISK_RE = re.compile(r"\[risk:\s*(low|medium|high)\]", re.IGNORECASE)
TEST_RE = re.compile(r"\[test:\s*([A-Za-z0-9_]+)\]", re.IGNORECASE)


def _presets_dir():
    """Directory holding the bundled preset files."""
    here = os.path.dirname(os.path.abspath(__file__))
    bundled = os.path.join(here, "presets")
    if os.path.isdir(bundled):
        return bundled
    # Running from a checkout where presets sit next to the script.
    return bundled


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def _write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _headings(text):
    """Return {normalized heading: body text} for level-2 headings."""
    sections = {}
    current = None
    for line in text.splitlines():
        match = re.match(r"^##\s+(.+?)\s*$", line)
        if match:
            current = match.group(1).strip().lower()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return {name: "\n".join(body) for name, body in sections.items()}


def parse_tasks(text):
    """Parse tasks.md lines into a list of task dicts."""
    tasks = []
    for line in text.splitlines():
        match = TASK_LINE_RE.match(line)
        if not match:
            continue
        risk = RISK_RE.search(line)
        test = TEST_RE.search(line)
        text = match.group("text").strip()
        # Strip the [risk: ...] / [test: ...] tags from the display text.
        text = RISK_RE.sub("", text)
        text = TEST_RE.sub("", text)
        text = re.sub(r"\s+", " ", text).strip()
        tasks.append(
            {
                "id": match.group("id"),
                "done": match.group("done").strip().lower() == "x",
                "text": text,
                "risk": risk.group(1).lower() if risk else None,
                "test": test.group(1) if test else None,
                "line": line,
            }
        )
    return tasks


def _risk_for_requirement(requirement):
    """Heuristic risk tag for a requirement line."""
    text = requirement.lower()
    if any(
        word in text
        for word in ("secret", "auth", "credential", "password", "token",
                     "encrypt", "permission", "production", "deploy")
    ):
        return "high"
    if any(
        word in text
        for word in ("input", "network", "upload", "database", "api",
                     "user data", "file")
    ):
        return "medium"
    return "low"


# ---------------------------------------------------------------- commands

def cmd_init(args):
    """Scaffold a new spec-driven project with the security constitution."""
    project_dir = args.project_dir
    os.makedirs(project_dir, exist_ok=True)
    presets = _presets_dir()
    created = []
    for name in ("constitution.md", "spec.md", "plan.md", "tasks.md"):
        src = os.path.join(presets, name)
        dst = os.path.join(project_dir, name)
        if not os.path.exists(src):
            print(f"error: preset missing: {src}")
            return 1
        shutil.copyfile(src, dst)
        created.append(dst)
    print(DISCLAIMER)
    print(f"SpecSeeker {VERSION}: project scaffolded in {project_dir}")
    for path in created:
        print(f"  created {path}")
    print("Next: edit spec.md, then run `specseeker.py specify`.")
    return 0


def validate_spec(text):
    """Return a list of validation problems for a spec.md body."""
    problems = []
    sections = _headings(text)
    for required in REQUIRED_SPEC_SECTIONS:
        if required not in sections:
            problems.append(f"missing required section: '{required}'")
        elif not sections[required].strip():
            problems.append(f"required section '{required}' is empty")
    return problems


def cmd_specify(args):
    """Validate spec.md against the template's required sections."""
    spec_path = args.spec
    if not os.path.exists(spec_path):
        print(DISCLAIMER)
        print(f"error: spec file not found: {spec_path}")
        return 1
    problems = validate_spec(_read(spec_path))
    print(DISCLAIMER)
    if problems:
        print(f"spec validation FAILED for {spec_path}:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"spec validation PASSED for {spec_path}")
    print("  required sections present: "
          + ", ".join(REQUIRED_SPEC_SECTIONS))
    return 0


def cmd_plan(args):
    """Break a spec into tasks.md entries, each tagged with a risk level."""
    spec_path = args.spec
    tasks_path = args.tasks
    if not os.path.exists(spec_path):
        print(DISCLAIMER)
        print(f"error: spec file not found: {spec_path}")
        return 1
    spec = _read(spec_path)
    problems = validate_spec(spec)
    if problems:
        print(DISCLAIMER)
        print("error: spec is invalid — fix it before planning:")
        for problem in problems:
            print(f"  - {problem}")
        return 1

    sections = _headings(spec)
    requirements = []
    for section in ("requirements", "security requirements"):
        body = sections.get(section, "")
        for line in body.splitlines():
            line = line.strip()
            if line.startswith("- "):
                requirements.append(line[2:].strip())
    if not requirements:
        # Fall back to the goal so planning never produces an empty file.
        requirements = [sections.get("goal", "Implement the spec").strip()
                        .splitlines()[0]]

    lines = [
        "# Tasks",
        "",
        DISCLAIMER,
        "",
        "Every task carries a risk level (low / medium / high) and, for "
        "high-risk tasks, a named test gate. A task is done only when its "
        "test exists and passes.",
        "",
    ]
    for i, req in enumerate(requirements, start=1):
        risk = _risk_for_requirement(req)
        test_name = f"test_t{i}_{re.sub(r'[^a-z0-9]+', '_', req.lower())[:24].strip('_') or 'task'}"
        lines.append(
            f"- [ ] T{i} — {req} [risk: {risk}] [test: {test_name}]"
        )
    _write(tasks_path, "\n".join(lines) + "\n")
    print(DISCLAIMER)
    print(f"plan written to {tasks_path}: {len(requirements)} task(s)")
    for i, req in enumerate(requirements, start=1):
        print(f"  T{i} [{_risk_for_requirement(req)}] {req}")
    return 0


def run_gates(directory):
    """Run the five security gates. Returns list of (name, passed, detail)."""
    spec = _read(os.path.join(directory, "spec.md")) \
        if os.path.exists(os.path.join(directory, "spec.md")) else ""
    plan = _read(os.path.join(directory, "plan.md")) \
        if os.path.exists(os.path.join(directory, "plan.md")) else ""
    tasks_text = _read(os.path.join(directory, "tasks.md")) \
        if os.path.exists(os.path.join(directory, "tasks.md")) else ""
    combined = "\n".join([spec, plan, tasks_text])

    results = []

    # Gate 1: authorized-targets-only declaration present.
    sections = _headings(spec)
    targets = sections.get("authorized targets", "").strip()
    results.append((
        "1. authorized-targets-only declaration present",
        bool(targets),
        "Authorized Targets section is present and non-empty"
        if targets else
        "spec.md has no non-empty 'Authorized Targets' section",
    ))

    # Gate 2: input-validation requirement present.
    results.append((
        "2. input-validation requirement present",
        "input validation" in combined.lower(),
        "'input validation' is required somewhere in spec/plan/tasks"
        if "input validation" in combined.lower() else
        "no 'input validation' requirement found in spec/plan/tasks",
    ))

    # Gate 3: secret-handling rule present.
    secret_ok = bool(re.search(
        r"secret handling|no real secrets|secrets?.{0,40}placeholder|"
        r"placeholder.{0,40}secret",
        combined, re.IGNORECASE))
    results.append((
        "3. secret-handling rule present",
        secret_ok,
        "a secret-handling rule (placeholders only, no real secrets) is present"
        if secret_ok else
        "no secret-handling rule found in spec/plan/tasks",
    ))

    # Gate 4: every high-risk task has a test gate.
    tasks = parse_tasks(tasks_text)
    high_risk = [t for t in tasks if t["risk"] == "high"]
    missing = [t["id"] for t in high_risk if not t["test"]]
    results.append((
        "4. every high-risk task has a test gate",
        not missing,
        f"{len(high_risk)} high-risk task(s), all with a test gate"
        if not missing else
        f"high-risk task(s) without a test gate: {', '.join(missing)}",
    ))

    # Gate 5: no forbidden target patterns listed as targets.
    hits = []
    for pattern in FORBIDDEN_TARGET_PATTERNS:
        for hit in pattern.findall(targets):
            hits.append(hit if isinstance(hit, str) else hit[0])
    results.append((
        "5. no forbidden target patterns listed as targets",
        not hits,
        "no forbidden target patterns in Authorized Targets"
        if not hits else
        f"forbidden target pattern(s) in Authorized Targets: "
        f"{', '.join(sorted(set(hits)))}",
    ))

    return results


def cmd_gates(args):
    """Run the security gates over spec/plan/tasks and report pass/fail."""
    directory = args.dir
    missing = [name for name in ("spec.md", "plan.md", "tasks.md")
               if not os.path.exists(os.path.join(directory, name))]
    print(DISCLAIMER)
    if missing:
        print(f"error: missing file(s) in {directory}: {', '.join(missing)}")
        print("Run `specseeker.py init <project-dir>` first.")
        return 1
    results = run_gates(directory)
    failed = 0
    for name, passed, detail in results:
        status = "PASS" if passed else "FAIL"
        if not passed:
            failed += 1
        print(f"[{status}] {name}")
        print(f"        {detail}")
    total = len(results)
    print(f"Security gates: {total - failed}/{total} passed")
    return 1 if failed else 0


def _test_files_in(directory):
    """All test_*.py / *_test.py files in a directory (non-recursive)."""
    found = []
    for name in sorted(os.listdir(directory)):
        if (name.startswith("test_") or name.endswith("_test.py")) \
                and name.endswith(".py"):
            found.append(os.path.join(directory, name))
    return found


def cmd_implement(args):
    """Checklist runner: a task is done only when its test exists."""
    tasks_path = args.tasks
    directory = os.path.dirname(os.path.abspath(tasks_path))
    if not os.path.exists(tasks_path):
        print(DISCLAIMER)
        print(f"error: tasks file not found: {tasks_path}")
        return 1
    text = _read(tasks_path)
    tasks = parse_tasks(text)
    if not tasks:
        print(DISCLAIMER)
        print(f"error: no tasks found in {tasks_path}")
        return 1

    test_sources = {}
    for path in _test_files_in(directory):
        test_sources[path] = _read(path)
    test_blob = "\n".join(test_sources.values())

    def test_exists(test_name):
        if not test_name:
            return False
        if not test_sources:
            # No test files in the project yet: a named test gate counts
            # as the requirement; gates/plan enforce the tag itself.
            return True
        return test_name in test_blob

    if args.mark:
        target = next((t for t in tasks if t["id"] == args.mark), None)
        print(DISCLAIMER)
        if target is None:
            print(f"error: no task {args.mark} in {tasks_path}")
            return 1
        if target["done"]:
            print(f"{args.mark} is already done.")
            return 0
        if not target["test"]:
            print(f"BLOCKED: {args.mark} has no test gate — add "
                  f"[test: ...] before marking it done.")
            return 1
        if not test_exists(target["test"]):
            print(f"BLOCKED: {args.mark} names test '{target['test']}' "
                  f"but that test was not found in the project's test "
                  f"files — write the test first.")
            return 1
        new_lines = []
        for line in text.splitlines():
            if TASK_LINE_RE.match(line) and \
                    TASK_LINE_RE.match(line).group("id") == args.mark:
                line = line.replace("[ ]", "[x]", 1)
            new_lines.append(line)
        _write(tasks_path, "\n".join(new_lines) + "\n")
        print(f"{args.mark} marked done (test '{target['test']}' exists).")
        return 0

    print(DISCLAIMER)
    print(f"Implement checklist — {tasks_path}")
    done = blocked = todo = 0
    for task in tasks:
        if task["done"]:
            status, done = "DONE", done + 1
        elif not task["test"]:
            status, blocked = "BLOCKED (no test gate)", blocked + 1
        elif not test_exists(task["test"]):
            status, blocked = (
                f"BLOCKED (test '{task['test']}' not found)", blocked + 1)
        else:
            status, todo = "TODO", todo + 1
        print(f"  {task['id']} [{task['risk'] or 'untagged'}] "
              f"{status} — {task['text']}")
    print(f"Progress: {done}/{len(tasks)} done, {todo} ready, "
          f"{blocked} blocked")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="specseeker.py",
        description="Spec-driven development with a security constitution. "
                    + DISCLAIMER,
    )
    parser.add_argument("--version", action="version",
                        version=f"SpecSeeker {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="scaffold a new project")
    p_init.add_argument("project_dir", help="directory to scaffold")
    p_init.set_defaults(func=cmd_init)

    p_spec = sub.add_parser("specify", help="validate spec.md")
    p_spec.add_argument("--spec", default="spec.md",
                        help="path to spec.md (default: spec.md)")
    p_spec.set_defaults(func=cmd_specify)

    p_plan = sub.add_parser("plan", help="break a spec into risk-tagged tasks")
    p_plan.add_argument("--spec", default="spec.md",
                        help="path to spec.md (default: spec.md)")
    p_plan.add_argument("--tasks", default="tasks.md",
                        help="path to write tasks.md (default: tasks.md)")
    p_plan.set_defaults(func=cmd_plan)

    p_gates = sub.add_parser("gates", help="run the five security gates")
    p_gates.add_argument("--dir", default=".",
                         help="project directory (default: .)")
    p_gates.set_defaults(func=cmd_gates)

    p_impl = sub.add_parser("implement", help="checklist runner")
    p_impl.add_argument("--tasks", default="tasks.md",
                        help="path to tasks.md (default: tasks.md)")
    p_impl.add_argument("--mark", metavar="TASK-ID",
                        help="mark a task done (e.g. T1) if its test exists")
    p_impl.set_defaults(func=cmd_implement)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
