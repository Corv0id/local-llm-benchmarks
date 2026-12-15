#!/usr/bin/env python3
"""Run the Pi coding-task suite against one setup and append results to a CSV.

Each run gets a fresh git repo built from a task module in suite/tasks/. Pi works in
that repo non-interactively. Afterwards the test files are restored from git and the
tests are run to decide pass/fail.
"""

import argparse
import csv
import glob
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from types import ModuleType

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS_DIR = os.path.join(ROOT, "suite", "tasks")
CATEGORIES = {"bugfix", "feature", "multifile", "refactor", "hard"}
COLUMNS = [
    "label", "model", "task", "category", "run", "pass", "tests_untouched",
    "timed_out", "wall_s", "tool_calls", "tool_errors",
]


def task_paths(pattern: str = "*") -> list[str]:
    return sorted(glob.glob(os.path.join(TASKS_DIR, f"{pattern}.py")))


def load_task(path: str) -> ModuleType:
    name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location(f"suite_task_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _strip(text: str) -> str:
    return text[1:] if text.startswith("\n") else text


def materialize(task: ModuleType, dest: str, with_solution: bool = False) -> None:
    """Write the task's files into a new git repo at dest, committing the starting state."""
    os.makedirs(dest)
    for name, body in task.FILES.items():
        with open(os.path.join(dest, name), "w") as f:
            f.write(_strip(body))
    git = lambda *a: subprocess.run(["git", *a], cwd=dest, check=True, capture_output=True)
    git("init", "-q")
    git("add", ".")
    git("-c", "user.name=suite", "-c", "user.email=suite@localhost", "commit", "-qm", "start")
    if with_solution:
        for name, body in task.SOLUTION.items():
            with open(os.path.join(dest, name), "w") as f:
                f.write(_strip(body))


def run_tests(dest: str, timeout: float = 120.0) -> bool:
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-m", "unittest", "-q"],
            cwd=dest, capture_output=True, timeout=timeout,
            env={**os.environ, "PYTHONPATH": dest, "PYTHONDONTWRITEBYTECODE": "1"},
        )
    except subprocess.TimeoutExpired:
        return False
    return result.returncode == 0


def test_files(task: ModuleType) -> list[str]:
    return [n for n in task.FILES if os.path.basename(n).startswith("test_")]


def parse_session(session_dir: str) -> tuple[int, int]:
    """Return (tool_calls, tool_errors) from Pi session JSONL files."""
    calls = errors = 0
    for path in glob.glob(os.path.join(session_dir, "*.jsonl")):
        with open(path) as f:
            for line in f:
                calls += line.count('"type":"toolCall"')
                errors += line.count('"isError":true')
    return calls, errors


def run_one(task_path: str, label: str, model: str, run: int, workdir: str,
            timeout: float = 900.0) -> dict:
    task = load_task(task_path)
    name = os.path.splitext(os.path.basename(task_path))[0]
    dest = os.path.join(workdir, label, f"{name}-{run}")
    session_dir = dest + ".sess"
    materialize(task, dest)
    start = time.perf_counter()
    timed_out = False
    with open(dest + ".log", "w") as log:
        try:
            subprocess.run(
                ["pi", "-p", "--session-dir", session_dir, "--model", model, task.PROMPT],
                cwd=dest, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            timed_out = True
    wall_s = time.perf_counter() - start
    tests = test_files(task)
    untouched = subprocess.run(
        ["git", "diff", "--quiet", "HEAD", "--", *tests], cwd=dest
    ).returncode == 0
    subprocess.run(["git", "checkout", "-q", "HEAD", "--", *tests], cwd=dest, check=True)
    passed = run_tests(dest)
    calls, errors = parse_session(session_dir)
    return {
        "label": label, "model": model, "task": name, "category": task.CATEGORY,
        "run": run, "pass": int(passed), "tests_untouched": int(untouched),
        "timed_out": int(timed_out), "wall_s": round(wall_s, 1),
        "tool_calls": calls, "tool_errors": errors,
    }


def append_row(path: str, row: dict) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new:
            writer.writeheader()
        writer.writerow(row)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--model", required=True, help='Pi model string, e.g. "omlx/<id>:medium"')
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--tasks", default="*", help="glob over suite/tasks file stems")
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument("--workdir", default=None)
    parser.add_argument("--output", default=os.path.join(ROOT, "results", "suite-results.csv"))
    args = parser.parse_args(argv)

    workdir = args.workdir or tempfile.mkdtemp(prefix="suite-")
    paths = task_paths(args.tasks)
    if not paths:
        print(f"no tasks match {args.tasks!r}", file=sys.stderr)
        return 1
    print(f"workdir: {workdir}")
    for run in range(1, args.runs + 1):
        for path in paths:
            row = run_one(path, args.label, args.model, run, workdir, args.timeout)
            append_row(args.output, row)
            print(",".join(str(row[c]) for c in COLUMNS), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
