import importlib.util
import json
import os
import tempfile
import unittest

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "run_suite.py")
_spec = importlib.util.spec_from_file_location("run_suite", _PATH)
suite = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(suite)


class TestEveryTaskIsValid(unittest.TestCase):
    def test_tasks_exist(self):
        self.assertGreater(len(suite.task_paths()), 0)

    def test_each_task(self):
        for path in suite.task_paths():
            name = os.path.basename(path)
            with self.subTest(task=name):
                task = suite.load_task(path)
                self.assertIn(task.CATEGORY, suite.CATEGORIES)
                self.assertIn("Do not edit test files", task.PROMPT)
                self.assertIn("python3 -m unittest -v", task.PROMPT)
                tests = suite.test_files(task)
                self.assertTrue(tests, "task needs at least one test_*.py")
                self.assertTrue(task.SOLUTION)
                for sol_name in task.SOLUTION:
                    self.assertNotIn(sol_name, tests, "SOLUTION must not change tests")
                with tempfile.TemporaryDirectory() as tmp:
                    start = os.path.join(tmp, "start")
                    solved = os.path.join(tmp, "solved")
                    suite.materialize(task, start)
                    self.assertFalse(suite.run_tests(start), "tests must fail on FILES")
                    suite.materialize(task, solved, with_solution=True)
                    self.assertTrue(suite.run_tests(solved), "tests must pass with SOLUTION")


class TestParseSession(unittest.TestCase):
    def test_counts_calls_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            lines = [
                {"message": {"content": [{"type": "toolCall"}, {"type": "toolCall"}]}},
                {"message": {"toolName": "bash", "isError": True}},
                {"message": {"toolName": "read", "isError": False}},
            ]
            with open(os.path.join(tmp, "s.jsonl"), "w") as f:
                for obj in lines:
                    f.write(json.dumps(obj, separators=(",", ":")) + "\n")
            self.assertEqual(suite.parse_session(tmp), (2, 1))

    def test_missing_dir(self):
        self.assertEqual(suite.parse_session("/nonexistent-dir"), (0, 0))


if __name__ == "__main__":
    unittest.main()
