#!/usr/bin/env python3
"""Tests for SpecSeeker.

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

All fixtures use clearly fake placeholders only. No real secrets, keys,
or passwords appear anywhere in this file.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import specseeker

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "specseeker.py")

GOOD_SPEC = """# Specification

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

## Goal

Build a small lab CLI that checks security headers on a local app.

## Authorized Targets

- `http://localhost:8000` (your own lab app)

## Non-Targets

- Production systems
- Any real-company domain

## Data Handled

- Lab test data only; no real user data, no real credentials.
- Secrets: none — placeholders only (e.g. `API_KEY=PLACEHOLDER`).

## Requirements

- List the security headers of the lab app
- Validate all input before use
- Handle secrets safely with placeholders only

## Security Requirements

- Input validation: all CLI arguments are validated.
- Secret handling: no real secrets in code or docs.
"""

GOOD_TASKS = """# Tasks

- [ ] T1 — Scaffold the project [risk: low] [test: test_init_creates_files]
- [ ] T2 — Validate all input before use [risk: high] [test: test_input_validation]
- [ ] T3 — Handle secrets safely [risk: high] [test: test_no_real_secrets]
"""

GOOD_PLAN = """# Plan

AUTHORIZED USE ONLY — only test systems you own or have written permission to test.

## Overview

Phases map to tasks.md.

## Risks

- Input validation is required on every boundary.
- Secret handling: placeholders only, no real secrets.
"""


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="specseeker-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def write(self, name, text, subdir=None):
        directory = os.path.join(self.tmp, subdir) if subdir else self.tmp
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def scaffold_good_project(self):
        self.write("spec.md", GOOD_SPEC)
        self.write("plan.md", GOOD_PLAN)
        self.write("tasks.md", GOOD_TASKS)
        return self.tmp

    def run_cli(self, *argv, cwd=None):
        return subprocess.run(
            [sys.executable, SCRIPT, *argv],
            cwd=cwd or self.tmp,
            capture_output=True, text=True, timeout=30,
        )


# ------------------------------------------------------------------- init

class TestInit(BaseTest):
    def test_init_creates_all_files(self):
        project = os.path.join(self.tmp, "myproj")
        result = self.run_cli("init", project)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name in ("constitution.md", "spec.md", "plan.md", "tasks.md"):
            path = os.path.join(project, name)
            self.assertTrue(os.path.exists(path), f"missing {name}")
            with open(path, encoding="utf-8") as fh:
                self.assertIn("AUTHORIZED USE ONLY", fh.read())

    def test_init_creates_project_dir(self):
        project = os.path.join(self.tmp, "nested", "proj")
        self.assertEqual(self.run_cli("init", project).returncode, 0)
        self.assertTrue(os.path.isdir(project))

    def test_init_constitution_has_security_rules(self):
        project = os.path.join(self.tmp, "proj2")
        self.run_cli("init", project)
        with open(os.path.join(project, "constitution.md"),
                  encoding="utf-8") as fh:
            text = fh.read()
        for phrase in ("Authorized Targets", "Input Validation",
                       "Secret Handling", "Least Privilege",
                       "Test Before Done"):
            self.assertIn(phrase, text)


# -------------------------------------------------------------- specify

class TestSpecify(BaseTest):
    def test_spec_validation_passes_on_good_spec(self):
        path = self.write("spec.md", GOOD_SPEC)
        self.assertEqual(specseeker.validate_spec(GOOD_SPEC), [])
        self.assertEqual(self.run_cli("specify", "--spec", path).returncode, 0)

    def test_spec_validation_fails_missing_section(self):
        bad = GOOD_SPEC.replace("## Non-Targets\n\n- Production systems\n"
                                "- Any real-company domain\n\n", "")
        problems = specseeker.validate_spec(bad)
        self.assertTrue(any("non-targets" in p for p in problems))

    def test_spec_validation_fails_empty_section(self):
        bad = GOOD_SPEC.replace(
            "Build a small lab CLI that checks security headers on a local app.",
            "")
        problems = specseeker.validate_spec(bad)
        self.assertTrue(any("goal" in p for p in problems))

    def test_specify_cli_fails_on_missing_file(self):
        result = self.run_cli("specify", "--spec", "nope.md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not found", result.stdout)

    def test_specify_cli_fails_on_bad_spec(self):
        path = self.write("spec.md", "# Specification\n\n## Goal\n\nx\n")
        result = self.run_cli("specify", "--spec", path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAILED", result.stdout)


# ------------------------------------------------------------------- plan

class TestPlan(BaseTest):
    def test_plan_writes_tasks_from_spec(self):
        self.write("spec.md", GOOD_SPEC)
        tasks_path = os.path.join(self.tmp, "tasks.md")
        result = self.run_cli("plan", "--spec",
                              os.path.join(self.tmp, "spec.md"),
                              "--tasks", tasks_path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with open(tasks_path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("List the security headers", text)
        self.assertIn("Validate all input", text)
        self.assertIn("Handle secrets safely", text)

    def test_plan_tags_risk_levels(self):
        self.write("spec.md", GOOD_SPEC)
        tasks_path = os.path.join(self.tmp, "tasks.md")
        self.run_cli("plan", "--spec", os.path.join(self.tmp, "spec.md"),
                     "--tasks", tasks_path)
        with open(tasks_path, encoding="utf-8") as fh:
            tasks = specseeker.parse_tasks(fh.read())
        by_text = {t["text"]: t for t in tasks}
        # Secret/auth wording -> high; input wording -> medium; plain -> low.
        self.assertEqual(by_text["Handle secrets safely with placeholders only"]["risk"], "high")
        self.assertEqual(by_text["Validate all input before use"]["risk"], "medium")
        self.assertEqual(by_text["List the security headers of the lab app"]["risk"], "low")

    def test_plan_gives_every_task_a_test_gate(self):
        self.write("spec.md", GOOD_SPEC)
        tasks_path = os.path.join(self.tmp, "tasks.md")
        self.run_cli("plan", "--spec", os.path.join(self.tmp, "spec.md"),
                     "--tasks", tasks_path)
        with open(tasks_path, encoding="utf-8") as fh:
            tasks = specseeker.parse_tasks(fh.read())
        self.assertTrue(tasks)
        for task in tasks:
            self.assertIsNotNone(task["test"], f"{task['id']} has no test")

    def test_plan_refuses_invalid_spec(self):
        self.write("spec.md", "# Specification\n\n## Goal\n\nx\n")
        result = self.run_cli("plan", "--spec",
                              os.path.join(self.tmp, "spec.md"))
        self.assertEqual(result.returncode, 1)


# ------------------------------------------------------------------ gates

class TestGates(BaseTest):
    def gate_status(self, directory=None):
        results = specseeker.run_gates(directory or self.tmp)
        return {name.split(". ", 1)[1]: passed for name, passed, _ in results}

    def test_all_gates_pass_on_good_project(self):
        self.scaffold_good_project()
        status = self.gate_status()
        self.assertEqual(len(status), 5)
        for name, passed in status.items():
            self.assertTrue(passed, f"gate failed unexpectedly: {name}")
        result = self.run_cli("gates", "--dir", self.tmp)
        self.assertEqual(result.returncode, 0)
        self.assertIn("5/5 passed", result.stdout)

    def test_gate1_fails_without_authorized_targets(self):
        self.scaffold_good_project()
        bad = GOOD_SPEC.replace(
            "- `http://localhost:8000` (your own lab app)", "")
        self.write("spec.md", bad)
        self.assertFalse(self.gate_status()["authorized-targets-only declaration present"])

    def test_gate1_fails_without_section(self):
        self.scaffold_good_project()
        bad = GOOD_SPEC.replace("## Authorized Targets\n\n", "## Targets\n\n")
        self.write("spec.md", bad)
        self.assertFalse(self.gate_status()["authorized-targets-only declaration present"])

    def test_gate2_fails_without_input_validation(self):
        self.scaffold_good_project()
        for name in ("spec.md", "plan.md", "tasks.md"):
            path = os.path.join(self.tmp, name)
            with open(path, encoding="utf-8") as fh:
                text = fh.read().replace("input validation", "checking")
            text = text.replace("Input validation", "Checking")
            text = text.replace("Validate all input", "Check everything")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        self.assertFalse(self.gate_status()["input-validation requirement present"])

    def test_gate2_passes_when_present(self):
        self.scaffold_good_project()
        self.assertTrue(self.gate_status()["input-validation requirement present"])

    def test_gate3_fails_without_secret_handling(self):
        self.scaffold_good_project()
        for name in ("spec.md", "plan.md", "tasks.md"):
            path = os.path.join(self.tmp, name)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            text = text.replace("Secret handling", "Credential notes")
            text = text.replace("no real secrets", "no live keys")
            text = text.replace("Handle secrets safely", "Store values safely")
            text = text.replace("Secrets: none — placeholders only",
                                "Values: none")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        self.assertFalse(self.gate_status()["secret-handling rule present"])

    def test_gate3_passes_when_present(self):
        self.scaffold_good_project()
        self.assertTrue(self.gate_status()["secret-handling rule present"])

    def test_gate4_fails_when_high_risk_task_has_no_test(self):
        self.scaffold_good_project()
        self.write("tasks.md", GOOD_TASKS.replace(
            " [test: test_input_validation]", "", 1))
        self.assertFalse(self.gate_status()["every high-risk task has a test gate"])

    def test_gate4_passes_when_all_high_risk_have_tests(self):
        self.scaffold_good_project()
        self.assertTrue(self.gate_status()["every high-risk task has a test gate"])

    def test_gate5_fails_on_real_company_domain_target(self):
        self.scaffold_good_project()
        bad = GOOD_SPEC.replace(
            "- `http://localhost:8000` (your own lab app)",
            "- `https://example-bank.com` (their production site)")
        self.write("spec.md", bad)
        self.assertFalse(self.gate_status()["no forbidden target patterns listed as targets"])

    def test_gate5_fails_on_production_target(self):
        self.scaffold_good_project()
        bad = GOOD_SPEC.replace(
            "- `http://localhost:8000` (your own lab app)",
            "- the production server at 203.0.113.10")
        self.write("spec.md", bad)
        self.assertFalse(self.gate_status()["no forbidden target patterns listed as targets"])

    def test_gate5_passes_on_localhost_targets(self):
        self.scaffold_good_project()
        self.assertTrue(self.gate_status()["no forbidden target patterns listed as targets"])

    def test_gates_cli_fails_and_reports_per_gate(self):
        self.scaffold_good_project()
        self.write("tasks.md", GOOD_TASKS.replace(
            " [test: test_input_validation]", "", 1))
        result = self.run_cli("gates", "--dir", self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertIn("[FAIL]", result.stdout)
        self.assertIn("[PASS]", result.stdout)
        self.assertIn("4/5 passed", result.stdout)

    def test_gates_cli_fails_on_missing_files(self):
        result = self.run_cli("gates", "--dir", self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing file", result.stdout)


# -------------------------------------------------------------- implement

class TestImplement(BaseTest):
    def test_implement_blocks_task_without_test_gate(self):
        self.write("tasks.md",
                  "- [ ] T1 — Do a risky thing [risk: high]\n")
        result = self.run_cli("implement", "--tasks",
                              os.path.join(self.tmp, "tasks.md"))
        self.assertEqual(result.returncode, 0)
        self.assertIn("BLOCKED (no test gate)", result.stdout)
        result = self.run_cli("implement", "--mark", "T1", "--tasks",
                              os.path.join(self.tmp, "tasks.md"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("BLOCKED", result.stdout)

    def test_implement_blocks_when_named_test_missing(self):
        self.write("tasks.md",
                  "- [ ] T1 — Validate input [risk: high] "
                  "[test: test_input_validation]\n")
        self.write("test_lab.py", "def test_something_else():\n    pass\n")
        result = self.run_cli("implement", "--mark", "T1", "--tasks",
                              os.path.join(self.tmp, "tasks.md"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("BLOCKED", result.stdout)
        self.assertIn("test_input_validation", result.stdout)

    def test_implement_allows_task_with_existing_test(self):
        self.write("tasks.md",
                  "- [ ] T1 — Validate input [risk: high] "
                  "[test: test_input_validation]\n")
        self.write("test_lab.py",
                   "def test_input_validation():\n    assert True\n")
        result = self.run_cli("implement", "--mark", "T1", "--tasks",
                              os.path.join(self.tmp, "tasks.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("marked done", result.stdout)
        with open(os.path.join(self.tmp, "tasks.md"), encoding="utf-8") as fh:
            tasks = specseeker.parse_tasks(fh.read())
        self.assertTrue(tasks[0]["done"])

    def test_implement_progress_report_counts(self):
        self.write("tasks.md",
                  "- [x] T1 — Done thing [risk: low] [test: test_a]\n"
                  "- [ ] T2 — Ready thing [risk: low] [test: test_b]\n"
                  "- [ ] T3 — Risky thing [risk: high]\n")
        result = self.run_cli("implement", "--tasks",
                              os.path.join(self.tmp, "tasks.md"))
        self.assertEqual(result.returncode, 0)
        self.assertIn("Progress: 1/3 done, 1 ready, 1 blocked",
                      result.stdout)

    def test_implement_mark_unknown_task_fails(self):
        self.write("tasks.md", GOOD_TASKS)
        result = self.run_cli("implement", "--mark", "T99", "--tasks",
                              os.path.join(self.tmp, "tasks.md"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("no task T99", result.stdout)


# ----------------------------------------------------------- CLI end to end

class TestCliEndToEnd(BaseTest):
    def test_full_workflow_end_to_end(self):
        project = os.path.join(self.tmp, "e2e")
        result = self.run_cli("init", project)
        self.assertEqual(result.returncode, 0)
        self.assertIn("AUTHORIZED USE ONLY", result.stdout)

        # The scaffolded spec template passes validation as shipped.
        result = self.run_cli("specify", "--spec",
                              os.path.join(project, "spec.md"))
        self.assertEqual(result.returncode, 0)
        self.assertIn("PASSED", result.stdout)

        result = self.run_cli("plan", "--spec",
                              os.path.join(project, "spec.md"),
                              "--tasks", os.path.join(project, "tasks.md"))
        self.assertEqual(result.returncode, 0)

        result = self.run_cli("gates", "--dir", project)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("5/5 passed", result.stdout)

        result = self.run_cli("implement", "--tasks",
                              os.path.join(project, "tasks.md"))
        self.assertEqual(result.returncode, 0)
        self.assertIn("Progress:", result.stdout)

    def test_no_args_shows_usage_error(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)

    def test_help_lists_all_subcommands(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        for cmd in ("init", "specify", "plan", "gates", "implement"):
            self.assertIn(cmd, result.stdout)

    def test_version_flag(self):
        result = self.run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn("SpecSeeker", result.stdout)


if __name__ == "__main__":
    unittest.main()
