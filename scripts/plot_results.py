from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_FILE = PROJECT_ROOT / "results" / "benchmark-results.csv"
OUTPUT_DIR = PROJECT_ROOT / "results" / "charts"


def load_synthetic_context_results() -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []

    with RESULTS_FILE.open(newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            if row["workload"] != "synthetic_context":
                continue

            rows.append(
                {
                    "prompt_tokens": float(row["prompt_tokens"]),
                    "generation_tok_s": float(row["generation_tok_s"]),
                    "peak_memory_gb": float(row["peak_memory_gb"]),
                }
            )

    return rows


def plot_peak_memory(rows: list[dict[str, float]]) -> None:
    plt.figure()
    plt.scatter(
        [row["prompt_tokens"] for row in rows],
        [row["peak_memory_gb"] for row in rows],
    )
    plt.xlabel("Prompt tokens")
    plt.ylabel("Peak memory (GB)")
    plt.title("Context Length vs Peak Memory")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "context_vs_peak_memory.png", dpi=150)
    plt.close()


def plot_generation_speed(rows: list[dict[str, float]]) -> None:
    plt.figure()
    plt.scatter(
        [row["prompt_tokens"] for row in rows],
        [row["generation_tok_s"] for row in rows],
    )
    plt.xlabel("Prompt tokens")
    plt.ylabel("Generation speed (tokens/s)")
    plt.title("Context Length vs Generation Speed")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "context_vs_generation_speed.png", dpi=150)
    plt.close()


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = load_synthetic_context_results()

    if not rows:
        raise RuntimeError("No synthetic_context benchmark results found.")

    plot_peak_memory(rows)
    plot_generation_speed(rows)


if __name__ == "__main__":
    main()
