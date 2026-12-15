import csv
import importlib.util
import io
import urllib.error
import json
import os
import tempfile
import unittest
from unittest import mock

_SPEC_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "bench_endpoint.py"
)
_spec = importlib.util.spec_from_file_location("bench_endpoint", _SPEC_PATH)
bench = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench)

FULL_RESPONSE = {
    "usage": {
        "prompt_tokens": 32,
        "completion_tokens": 640,
        "completion_tokens_details": {"reasoning_tokens": 280},
        "time_to_first_token": 4.95,
        "prompt_tokens_per_second": 6.46,
        "generation_tokens_per_second": 51.47,
    }
}


class TestBuildPrompt(unittest.TestCase):
    def test_repeat_counts(self):
        self.assertEqual(bench.build_prompt(1200), bench.SENTENCE * 100)
        self.assertEqual(bench.build_prompt(0), bench.SENTENCE)

    def test_cache_busted_prefixes_nonce(self):
        a = bench.cache_busted("body", "run-1")
        b = bench.cache_busted("body", "run-2")
        self.assertTrue(a.startswith("[run-1] ") and a.endswith("body"))
        self.assertNotEqual(a[:8], b[:8])


class TestBuildPromptFromText(unittest.TestCase):
    def test_target_length(self):
        prompt = bench.build_prompt_from_text("abc", 10)
        self.assertEqual(len(prompt), 37)
        self.assertTrue(prompt.startswith("abc\n\nabc"))

    def test_short_request_exact_length(self):
        for tokens in (1, 5, 1000):
            target = max(1, int(tokens * bench.CHARS_PER_TOKEN))
            self.assertEqual(len(bench.build_prompt_from_text("abc", tokens)), target)

    def test_long_text_truncated(self):
        text = "x" * 5000
        target = max(1, int(10 * bench.CHARS_PER_TOKEN))
        prompt = bench.build_prompt_from_text(text, 10)
        self.assertEqual(len(prompt), target)
        self.assertEqual(prompt, text[:target])

    def test_empty_text_raises(self):
        for text in ("", "   \n\t "):
            with self.assertRaises(ValueError):
                bench.build_prompt_from_text(text, 10)


class TestMainPromptFile(unittest.TestCase):
    def test_prompt_file_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "code_prompt.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("def hello():\n    return 42\n")
            with mock.patch.object(bench, "request_completion",
                                   return_value=FULL_RESPONSE) as rc:
                code = bench.main([
                    "--model", "m", "--label", "l", "--runs", "1",
                    "--prompt-file", path, "--output",
                    os.path.join(tmp, "out.csv"),
                ])
        self.assertEqual(code, 0)
        self.assertEqual(rc.call_count, 1)
        prompt = rc.call_args[0][2]
        self.assertIn("Summarize what the following code does", prompt)
        self.assertIn("def hello():", prompt)


class TestExtractRow(unittest.TestCase):
    def test_full_usage(self):
        row = bench.extract_row(
            FULL_RESPONSE,
            label="l", model="m", target_prompt_tokens=32, run=1, wall_s=1.23456,
        )
        self.assertEqual(
            list(row.keys()),
            ["label", "model", "target_prompt_tokens", "run",
             "prompt_tokens", "completion_tokens", "reasoning_tokens",
             "ttft_s", "prompt_tok_s", "gen_tok_s", "wall_s"],
        )
        self.assertEqual(row["prompt_tokens"], 32)
        self.assertEqual(row["completion_tokens"], 640)
        self.assertEqual(row["reasoning_tokens"], 280)
        self.assertEqual(row["ttft_s"], 4.95)
        self.assertEqual(row["prompt_tok_s"], 6.46)
        self.assertEqual(row["gen_tok_s"], 51.47)
        self.assertEqual(row["wall_s"], 1.235)

    def test_missing_fields(self):
        row = bench.extract_row(
            {"usage": {"prompt_tokens": 10}},
            label="l", model="m", target_prompt_tokens=10, run=1, wall_s=0.5,
        )
        self.assertEqual(row["prompt_tokens"], 10)
        for key in ("completion_tokens", "reasoning_tokens",
                    "ttft_s", "prompt_tok_s", "gen_tok_s"):
            self.assertEqual(row[key], "")


class TestAppendRows(unittest.TestCase):
    def test_header_written_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out", "results.csv")
            row = bench.extract_row(
                {"usage": {"prompt_tokens": 1}},
                label="a", model="m", target_prompt_tokens=1, run=1, wall_s=0.1,
            )
            bench.append_rows(path, [row])
            bench.append_rows(path, [row])
            with open(path, newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            with open(path) as f:
                self.assertEqual(f.read().count("label,"), 1)


class TestRequestCompletion(unittest.TestCase):
    def _mock_urlopen(self, body):
        mock_open = mock.Mock(return_value=mock.MagicMock(
            __enter__=mock.Mock(return_value=mock.Mock(
                read=mock.Mock(return_value=json.dumps(body).encode())
            ))
        ))
        return mock_open

    def test_url_auth_and_reasoning(self):
        body = {"usage": {"prompt_tokens": 1}}
        mock_open = self._mock_urlopen(body)
        with mock.patch("urllib.request.urlopen", mock_open):
            bench.request_completion(
                "http://x/v1/", "m", "p", 8, "secret", "low", timeout=1.0
            )
        req = mock_open.call_args[0][0]
        self.assertEqual(req.full_url, "http://x/v1/chat/completions")
        self.assertEqual(req.get_header("Authorization"), "Bearer secret")
        payload = json.loads(req.data)
        self.assertEqual(payload["reasoning_effort"], "low")

        mock_open2 = self._mock_urlopen(body)
        with mock.patch("urllib.request.urlopen", mock_open2):
            bench.request_completion(
                "http://x/v1", "m", "p", 8, None, None, timeout=1.0
            )
        req2 = mock_open2.call_args[0][0]
        self.assertIsNone(req2.get_header("Authorization"))
        payload2 = json.loads(req2.data)
        self.assertNotIn("reasoning_effort", payload2)

    def test_error_raises(self):
        body = {"error": {"message": "boom"}}
        mock_open = self._mock_urlopen(body)
        with mock.patch("urllib.request.urlopen", mock_open):
            with self.assertRaises(RuntimeError) as ctx:
                bench.request_completion(
                    "http://x/v1", "m", "p", 8, None, None, timeout=1.0
                )
        self.assertEqual(str(ctx.exception), "boom")

    def test_http_error_raises(self):
        url = "http://x/v1/chat/completions"
        exc = urllib.error.HTTPError(
            url, 401, "Unauthorized", {},
            io.BytesIO(b'{"error": {"message": "API key required"}}'),
        )
        mock_open = mock.Mock(side_effect=exc)
        with mock.patch("urllib.request.urlopen", mock_open):
            with self.assertRaises(RuntimeError) as ctx:
                bench.request_completion(
                    "http://x/v1", "m", "p", 8, None, None, timeout=1.0
                )
        self.assertIn("API key required", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()