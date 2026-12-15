import csv
import importlib.util
import os
import tempfile
import unittest

_SPEC_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "plot_engine_ab.py"
)
_spec = importlib.util.spec_from_file_location("plot_engine_ab", _SPEC_PATH)
plot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(plot)

SPEED_HEADER = [
    "label",
    "model",
    "target_prompt_tokens",
    "run",
    "prompt_tokens",
    "completion_tokens",
    "reasoning_tokens",
    "ttft_s",
    "prompt_tok_s",
    "gen_tok_s",
    "wall_s",
]

SUITE_HEADER = [
    "label",
    "model",
    "task",
    "category",
    "run",
    "pass",
    "tests_untouched",
    "timed_out",
    "wall_s",
    "tool_calls",
    "tool_errors",
]


def _write_csv(path, header, rows):
    with open(path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def _speed_row(label, target, run, prompt_tokens, prompt_tok_s, gen_tok_s, ttft="1.5"):
    return [
        label,
        "qwen",
        target,
        run,
        prompt_tokens,
        128,
        32,
        ttft,
        prompt_tok_s,
        gen_tok_s,
        10.0,
    ]


class TestLoadSpeed(unittest.TestCase):
    def test_parses_and_filters_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "engine-ab.csv")
            _write_csv(
                path,
                SPEED_HEADER,
                [
                    _speed_row("A-mlx-mtp|code", 1000, 1, 1000, "500.0", "50.0"),
                    _speed_row("A-mlx-mtp|synthetic", 1000, 1, 1000, "500.0", "50.0"),
                    _speed_row("no-pipe-label", 1000, 1, 1000, "500.0", "50.0"),
                    _speed_row("X-unknown|code", 1000, 1, 1000, "500.0", "50.0"),
                ],
            )
            rows = plot.load_speed(path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["setup"], "A-mlx-mtp")
            self.assertEqual(rows[0]["prompt_type"], "code")
            self.assertEqual(rows[0]["target_prompt_tokens"], 1000)
            self.assertEqual(rows[0]["prompt_tokens"], 1000)
            self.assertEqual(rows[0]["gen_tok_s"], 50.0)
            self.assertEqual(rows[0]["ttft_s"], 1.5)

    def test_missing_cells_are_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "engine-ab.csv")
            _write_csv(
                path,
                SPEED_HEADER,
                [_speed_row("C-gguf-dflash2|code", 500, 1, 500, "", "", "")],
            )
            rows = plot.load_speed(path)
            self.assertEqual(len(rows), 1)
            self.assertIsNone(rows[0]["gen_tok_s"])
            self.assertIsNone(rows[0]["prompt_tok_s"])
            self.assertIsNone(rows[0]["ttft_s"])


class TestSpeedSeries(unittest.TestCase):
    def _rows(self):
        return [
            {"setup": "A-mlx-mtp", "prompt_type": "code", "target_prompt_tokens": t,
             "prompt_tokens": t, "gen_tok_s": g, "prompt_tok_s": 1.0, "ttft_s": 0.1}
            for t, g in [(2000, 40.0), (1000, 60.0), (1000, 50.0)]
        ]

    def test_means_and_sort_order(self):
        series = plot.speed_series(self._rows(), "A-mlx-mtp", "code", "gen_tok_s")
        self.assertEqual(series, [(1000.0, 55.0), (2000.0, 40.0)])

    def test_none_skipped_and_empty_target_dropped(self):
        rows = self._rows()
        rows.append({"setup": "A-mlx-mtp", "prompt_type": "code", "target_prompt_tokens": 3000,
                     "prompt_tokens": 3000, "gen_tok_s": None, "prompt_tok_s": 1.0, "ttft_s": 0.1})
        series = plot.speed_series(rows, "A-mlx-mtp", "code", "gen_tok_s")
        self.assertEqual(series, [(1000.0, 55.0), (2000.0, 40.0)])


class TestLoadSuiteAndSummary(unittest.TestCase):
    def _fixture(self, tmp):
        path = os.path.join(tmp, "suite-results.csv")
        rows = []
        for setup in ("A-mlx-mtp", "C-gguf-dflash2"):
            for run in (1, 2):
                for task_idx, task in enumerate(("t1", "t2")):
                    passed = 1 if task_idx == 0 and run == 1 else 0
                    rows.append(
                        [
                            setup, "qwen", task, "code", run, passed,
                            1 if passed else 0, 0,
                            10.0 + task_idx, 5, 1 if not passed else 0,
                        ]
                    )
        _write_csv(path, SUITE_HEADER, rows)
        return path

    def test_load_suite_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = plot.load_suite(self._fixture(tmp))
            self.assertEqual(len(rows), 8)
            self.assertIsInstance(rows[0]["pass"], int)
            self.assertIsInstance(rows[0]["wall_s"], float)
            self.assertIsInstance(rows[0]["tool_errors"], int)

    def test_summary_math(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = plot.load_suite(self._fixture(tmp))
            summary = plot.suite_summary(rows)
            self.assertEqual(set(summary), {"A-mlx-mtp", "C-gguf-dflash2"})
            for setup in summary:
                entry = summary[setup]
                # 4 rows per setup, 1 pass each run 1 => 25% pass rate
                self.assertEqual(entry["pass_rate"], 25.0)
                self.assertEqual(entry["runs"], 2)
                # per-run wall sum is 10+11=21 in both runs
                self.assertEqual(entry["mean_total_wall_s"], 21.0)
                self.assertEqual(entry["tests_edited"], 3)
                self.assertEqual(entry["tool_errors"], 3)


class TestLoadPolyglot(unittest.TestCase):
    def _write(self, tmp, content):
        setup_dir = os.path.join(tmp, "A-mlx-mtp")
        os.makedirs(setup_dir)
        path = os.path.join(setup_dir, "stats.txt")
        with open(path, "w") as fh:
            fh.write(content)
        return path

    def test_present_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(
                tmp,
                "benchmark set: polyglot\n"
                "  pass_rate_1: 60.0\n"
                "  pass_rate_2: 80.0\n"
                "  seconds_per_case: 12.5\n"
                "  percent_cases_well_formed: 100.0\n"
                "  test_cases: 225\n",
            )
            stats = plot.load_polyglot(path)
            self.assertEqual(stats["pass_rate_1"], 60.0)
            self.assertEqual(stats["pass_rate_2"], 80.0)
            self.assertEqual(stats["seconds_per_case"], 12.5)
            self.assertEqual(stats["percent_cases_well_formed"], 100.0)
            self.assertEqual(stats["test_cases"], 225.0)

    def test_missing_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "  pass_rate_1: 42.0\n")
            stats = plot.load_polyglot(path)
            self.assertEqual(stats["pass_rate_1"], 42.0)
            self.assertIsNone(stats["pass_rate_2"])
            self.assertIsNone(stats["test_cases"])

    def test_missing_file(self):
        self.assertIsNone(plot.load_polyglot("/nonexistent/stats.txt"))


class TestPlotAll(unittest.TestCase):
    def _fixture(self, tmp, with_polyglot=True):
        results_dir = os.path.join(tmp, "results")
        os.makedirs(results_dir)
        _write_csv(
            os.path.join(results_dir, "engine-ab.csv"),
            SPEED_HEADER,
            [
                _speed_row("A-mlx-mtp|code", 1000, 1, 1000, "500.0", "50.0"),
                _speed_row("A-mlx-mtp|code", 2000, 1, 2000, "510.0", "40.0"),
                _speed_row("C-gguf-dflash2|synthetic", 1000, 1, 1000, "300.0", "30.0"),
                _speed_row("C-gguf-dflash2|synthetic", 2000, 1, 2000, "310.0", "25.0"),
            ],
        )
        _write_csv(
            os.path.join(results_dir, "suite-results.csv"),
            SUITE_HEADER,
            [
                ["A-mlx-mtp", "qwen", "t1", "code", 1, 1, 1, 0, "100.0", 5, 0],
                ["C-gguf-dflash2", "qwen", "t1", "code", 1, 0, 0, 0, "200.0", 5, 2],
            ],
        )
        if with_polyglot:
            for setup in ("A-mlx-mtp", "C-gguf-dflash2"):
                stats_dir = os.path.join(results_dir, "polyglot", setup)
                os.makedirs(stats_dir)
                with open(os.path.join(stats_dir, "stats.txt"), "w") as fh:
                    fh.write("  pass_rate_1: 60.0\n  pass_rate_2: 80.0\n")
        return results_dir

    def test_suite_bars_one_per_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = {
                "A-mlx-mtp": {"mean_total_wall_s": 100.0, "pass_rate": 50.0},
                "C-gguf-dflash2": {"mean_total_wall_s": 200.0, "pass_rate": 25.0},
            }
            path = os.path.join(tmp, "suite_wall_time.png")
            bars = plot._plot_suite(summary, path)
            self.assertEqual(len(bars.patches), 2)
            # A on top after inversion (bar centred at y=0)
            self.assertAlmostEqual(bars.patches[0].get_y(), -0.25)
            self.assertTrue(os.path.exists(path))

    def test_writes_four_pngs(self):
        with tempfile.TemporaryDirectory() as tmp:
            results_dir = self._fixture(tmp)
            charts_dir = os.path.join(tmp, "charts")
            written = plot.plot_all(results_dir, charts_dir)
            self.assertEqual(len(written), 4)
            for path in written:
                self.assertTrue(os.path.exists(path))
                self.assertGreater(os.path.getsize(path), 0)
            names = {os.path.basename(p) for p in written}
            self.assertEqual(
                names,
                {
                    "decode_vs_context.png",
                    "prefill_vs_context.png",
                    "suite_wall_time.png",
                    "polyglot_pass_rate.png",
                },
            )

    def test_writes_three_without_polyglot(self):
        with tempfile.TemporaryDirectory() as tmp:
            results_dir = self._fixture(tmp, with_polyglot=False)
            charts_dir = os.path.join(tmp, "charts")
            written = plot.plot_all(results_dir, charts_dir)
            names = {os.path.basename(p) for p in written}
            self.assertNotIn("polyglot_pass_rate.png", names)
            self.assertEqual(len(written), 3)


if __name__ == "__main__":
    unittest.main()