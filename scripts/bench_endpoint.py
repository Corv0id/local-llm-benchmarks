#!/usr/bin/env python3
"""Benchmark an OpenAI-compatible chat server and append results to a CSV."""

import argparse
import csv
import json
import os
import time
import urllib.error
import urllib.request


def _error_message(error) -> str:
    if isinstance(error, dict) and "message" in error:
        return str(error["message"])
    return str(error)

SENTENCE = "In Python, explain this codebase design pattern and its tradeoffs. "
CHARS_PER_TOKEN = 3.75

COLUMNS = [
    "label", "model", "target_prompt_tokens", "run",
    "prompt_tokens", "completion_tokens", "reasoning_tokens",
    "ttft_s", "prompt_tok_s", "gen_tok_s", "wall_s",
]


def build_prompt(prompt_tokens: int) -> str:
    return SENTENCE * max(1, prompt_tokens // 12)


def build_prompt_from_text(text: str, prompt_tokens: int) -> str:
    if not text.strip():
        raise ValueError("text must not be empty")
    target = max(1, int(prompt_tokens * CHARS_PER_TOKEN))
    joined = text
    while len(joined) < target:
        joined += "\n\n" + text
    return joined[:target]


def cache_busted(prompt: str, nonce: str) -> str:
    """Prefix a unique nonce so servers cannot reuse a cached prompt prefix."""
    return f"[{nonce}] {prompt}"


def request_completion(
    base_url: str,
    model: str,
    prompt: str,
    max_tokens: int,
    api_key: str | None,
    reasoning_effort: str | None,
    timeout: float = 600.0,
) -> dict:
    url = base_url.rstrip("/") + "/chat/completions"
    body: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "stream": False,
    }
    if reasoning_effort is not None:
        body["reasoning_effort"] = reasoning_effort
    headers = {"Content-Type": "application/json"}
    if api_key is not None:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            payload = json.loads(body)
        except Exception:
            raise RuntimeError(f"HTTP {e.code}: {body.decode(errors='replace')}") from e
        if isinstance(payload, dict) and "error" in payload:
            raise RuntimeError(_error_message(payload["error"])) from e
        raise RuntimeError(f"HTTP {e.code}: {body.decode(errors='replace')}") from e
    if "error" in data:
        raise RuntimeError(_error_message(data["error"]))
    return data


def extract_row(
    response: dict,
    *,
    label: str,
    model: str,
    target_prompt_tokens: int,
    run: int,
    wall_s: float,
) -> dict:
    usage = response.get("usage", {}) or {}
    details = usage.get("completion_tokens_details") or {}
    return {
        "label": label,
        "model": model,
        "target_prompt_tokens": target_prompt_tokens,
        "run": run,
        "prompt_tokens": usage.get("prompt_tokens", ""),
        "completion_tokens": usage.get("completion_tokens", ""),
        "reasoning_tokens": details.get("reasoning_tokens", ""),
        "ttft_s": usage.get("time_to_first_token", ""),
        "prompt_tok_s": usage.get("prompt_tokens_per_second", ""),
        "gen_tok_s": usage.get("generation_tokens_per_second", ""),
        "wall_s": round(wall_s, 3),
    }


def append_rows(path: str, rows: list[dict]) -> None:
    if rows:
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
    write_header = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model", required=True)
    parser.add_argument("--prompt-tokens", type=int, default=1000)
    parser.add_argument("--prompt-file", default=None)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--label", required=True)
    parser.add_argument("--reasoning-effort", default=None)
    parser.add_argument("--output", default="results/endpoint-results.csv")
    args = parser.parse_args(argv)

    api_key = os.environ.get("OPENAI_API_KEY")
    if args.prompt_file is not None:
        with open(args.prompt_file, encoding="utf-8") as f:
            contents = f.read()
        prompt = (
            "Summarize what the following code does in three sentences.\n\n"
            + build_prompt_from_text(contents, args.prompt_tokens)
        )
    else:
        prompt = build_prompt(args.prompt_tokens)
    rows = []
    for run in range(1, args.runs + 1):
        start = time.perf_counter()
        response = request_completion(
            args.base_url, args.model,
            cache_busted(prompt, f"{args.label}-{run}-{time.time_ns()}"),
            args.max_tokens,
            api_key, args.reasoning_effort,
        )
        wall_s = time.perf_counter() - start
        row = extract_row(
            response,
            label=args.label,
            model=args.model,
            target_prompt_tokens=args.prompt_tokens,
            run=run,
            wall_s=wall_s,
        )
        rows.append(row)
        print(
            f"run {run}: prompt_tokens={row['prompt_tokens']} "
            f"ttft_s={row['ttft_s']} prompt_tok_s={row['prompt_tok_s']} "
            f"gen_tok_s={row['gen_tok_s']}"
        )
    append_rows(args.output, rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())