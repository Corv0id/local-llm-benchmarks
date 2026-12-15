#!/usr/bin/env python3
"""Plot engine A/B benchmark results as PNG charts."""

import argparse
import csv
import os
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

SETUPS = [
    ("A-mlx-mtp", "oMLX + MTP (MLX 4-bit)", "#257de0"),
    ("C-gguf-dflash2", "oMLX + DFlash2 (GGUF Q4)", "#f47230"),
]
TEXT, TEXT2, GRID = "#191919", "#666666", "#e5e5e5"

FOOTNOTE = (
    "Qwen4-35B-A3B · M5 Pro 48 GB · oMLX 0.8.6rc2 · "
    "github.com/Corv0id/local-llm-benchmarks"
)

_SETUP_NAMES = {name for name, _, _ in SETUPS}

POLYGLOT_KEYS = [
    "pass_rate_1",
    "pass_rate_2",
    "seconds_per_case",
    "percent_cases_well_formed",
    "test_cases",
]


def _float(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def load_speed(path):
    rows = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            label = row.get("label") or ""
            if "|" not in label:
                continue
            setup, _, prompt_type = label.partition("|")
            if setup not in _SETUP_NAMES:
                continue
            rows.append(
                {
                    "setup": setup,
                    "prompt_type": prompt_type,
                    "target_prompt_tokens": int(row["target_prompt_tokens"]),
                    "prompt_tokens": int(row["prompt_tokens"]),
                    "gen_tok_s": _float(row.get("gen_tok_s")),
                    "prompt_tok_s": _float(row.get("prompt_tok_s")),
                    "ttft_s": _float(row.get("ttft_s")),
                }
            )
    return rows


def speed_series(rows, setup, prompt_type, field):
    by_target = {}
    for row in rows:
        if row["setup"] != setup or row["prompt_type"] != prompt_type:
            continue
        by_target.setdefault(row["target_prompt_tokens"], []).append(row)
    points = []
    for target in sorted(by_target):
        tokens = [r["prompt_tokens"] for r in by_target[target]]
        values = [r[field] for r in by_target[target] if r[field] is not None]
        if not values:
            continue
        points.append((sum(tokens) / len(tokens), sum(values) / len(values)))
    return points


def load_suite(path):
    rows = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            rows.append(
                {
                    "setup": row.get("label") or "",
                    "task": row.get("task") or "",
                    "run": int(row["run"]),
                    "pass": int(row["pass"]),
                    "tests_untouched": int(row["tests_untouched"]),
                    "timed_out": int(row["timed_out"]),
                    "wall_s": float(row["wall_s"]),
                    "tool_errors": int(row["tool_errors"]),
                }
            )
    return rows


def suite_summary(rows):
    summary = {}
    for setup in _SETUP_NAMES:
        setup_rows = [r for r in rows if r["setup"] == setup]
        if not setup_rows:
            continue
        runs = sorted({r["run"] for r in setup_rows})
        per_run_wall = 0.0
        for run in runs:
            per_run_wall += sum(r["wall_s"] for r in setup_rows if r["run"] == run)
        summary[setup] = {
            "pass_rate": 100.0 * sum(r["pass"] for r in setup_rows) / len(setup_rows),
            "runs": len(runs),
            "mean_total_wall_s": per_run_wall / len(runs),
            "tests_edited": sum(1 for r in setup_rows if r["tests_untouched"] == 0),
            "tool_errors": sum(r["tool_errors"] for r in setup_rows),
        }
    return summary


def load_polyglot(path):
    try:
        with open(path) as fh:
            text = fh.read()
    except OSError:
        return None
    result = {}
    for key in POLYGLOT_KEYS:
        match = re.search(rf"^\s*{re.escape(key)}\s*:\s*([-+0-9.eE]+)", text, re.MULTILINE)
        result[key] = float(match.group(1)) if match else None
    return result


def _style_ax(ax, title):
    ax.set_title(title, loc="left", color=TEXT, fontsize=13)
    ax.tick_params(colors=TEXT2, labelsize=9)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_color(TEXT2)
    ax.set_yticks(ax.get_yticks())
    ax.yaxis.grid(True, color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)


def _footnote(fig):
    fig.text(0.01, 0.02, FOOTNOTE, color=TEXT2, fontsize=8)


def _new_fig():
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    fig.patch.set_facecolor("white")
    return fig, ax


def _plot_speed(points_by_series, path, y_label, title, end_labels=True):
    fig, ax = _new_fig()
    for setup, name, color in SETUPS:
        for prompt_type, style in (("code", "-"), ("synthetic", "--")):
            points = points_by_series.get((setup, prompt_type))
            if not points:
                continue
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            ax.plot(
                xs,
                ys,
                style,
                color=color,
                linewidth=2,
                marker="o",
                markersize=6,
                label=f"{name} · {prompt_type}",
            )
            if end_labels:
                ax.text(
                    xs[-1],
                    ys[-1],
                    f" {ys[-1]:.1f}",
                    va="center",
                    color=TEXT,
                    fontsize=9,
                )
    ax.set_xlabel("Prompt tokens", color=TEXT2)
    ax.set_ylabel(y_label, color=TEXT2)
    ax.set_ylim(bottom=0)
    _style_ax(ax, title)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        ncol=2,
        frameon=False,
        fontsize=8,
    )
    _footnote(fig)
    fig.subplots_adjust(bottom=0.32)
    fig.savefig(path)
    plt.close(fig)
    return path


def _plot_suite(summary, path):
    fig, ax = _new_fig()
    names = [name for setup, name, _ in SETUPS if setup in summary]
    values = [summary[setup]["mean_total_wall_s"] for setup, _, _ in SETUPS if setup in summary]
    colors = [color for setup, _, color in SETUPS if setup in summary]
    bars = ax.barh(range(len(names)), values, height=0.5, color=colors)
    for i, (name, entry) in enumerate(zip(names, (summary[setup] for setup, _, _ in SETUPS if setup in summary))):
        ax.text(
            entry["mean_total_wall_s"],
            i,
            f" {entry['mean_total_wall_s']:.0f} s · {entry['pass_rate']:.0f}% pass",
            va="center",
            color=TEXT,
            fontsize=9,
        )
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    if values:
        ax.set_xlim(0, max(values) * 1.35)
    ax.set_xlabel("Seconds for all 19 tasks (mean of runs)", color=TEXT2)
    _style_ax(ax, "Coding-task suite: time to finish")
    ax.xaxis.grid(True, color=GRID, linewidth=1)
    ax.yaxis.grid(False)
    _footnote(fig)
    fig.subplots_adjust(left=0.30, right=0.85, bottom=0.18)
    fig.savefig(path)
    plt.close(fig)
    return bars


def _plot_polyglot(stats_by_setup, path):
    fig, ax = _new_fig()
    x_positions = range(len(SETUPS))
    bar_width = 0.35
    for i, (setup, name, color) in enumerate(SETUPS):
        stats = stats_by_setup.get(setup)
        if stats is None:
            continue
        p1 = stats.get("pass_rate_1")
        p2 = stats.get("pass_rate_2")
        if p1 is not None:
            ax.bar(
                i - (bar_width + 0.02) / 2,
                p1,
                width=bar_width,
                color="white",
                edgecolor=color,
                linewidth=2,
                hatch="//",
            )
            ax.text(
                i - (bar_width + 0.02) / 2,
                p1,
                f"{p1:.0f}",
                ha="center",
                va="bottom",
                color=TEXT,
                fontsize=9,
            )
        if p2 is not None:
            ax.bar(
                i + (bar_width + 0.02) / 2,
                p2,
                width=bar_width,
                color=color,
            )
            ax.text(
                i + (bar_width + 0.02) / 2,
                p2,
                f"{p2:.0f}",
                ha="center",
                va="bottom",
                color=TEXT,
                fontsize=9,
            )
    ax.set_xticks(list(x_positions), [name for _, name, _ in SETUPS])
    ax.tick_params(axis="x", labelsize=8)
    ax.set_ylabel("Exercises passed (%)", color=TEXT2)
    ax.set_ylim(0, 100)
    _style_ax(ax, "Aider Polyglot (225 exercises)")
    from matplotlib.patches import Patch

    ax.legend(
        handles=[
            Patch(facecolor="white", edgecolor="#888888", hatch="//", label="1st try"),
            Patch(facecolor="#888888", label="after 2nd try"),
        ],
        frameon=False,
        loc="upper right",
        fontsize=8,
    )
    _footnote(fig)
    fig.subplots_adjust(bottom=0.18)
    fig.savefig(path)
    plt.close(fig)
    return path


def plot_all(results_dir, charts_dir):
    os.makedirs(charts_dir, exist_ok=True)
    written = []

    speed_path = os.path.join(results_dir, "engine-ab.csv")
    if os.path.exists(speed_path):
        rows = load_speed(speed_path)

        def _points(field):
            out = {}
            for setup, _, _ in SETUPS:
                for prompt_type in ("code", "synthetic"):
                    out[(setup, prompt_type)] = speed_series(rows, setup, prompt_type, field)
            return out

        gen = _points("gen_tok_s")
        if any(gen.values()):
            written.append(
                _plot_speed(
                    gen,
                    os.path.join(charts_dir, "decode_vs_context.png"),
                    "Decode speed (tokens/s)",
                    "Decode speed vs context length",
                )
            )
        prefill = _points("prompt_tok_s")
        if any(prefill.values()):
            written.append(
                _plot_speed(
                    prefill,
                    os.path.join(charts_dir, "prefill_vs_context.png"),
                    "Prefill speed (tokens/s)",
                    "Prefill speed vs context length",
                    end_labels=False,
                )
            )

    suite_path = os.path.join(results_dir, "suite-results.csv")
    if os.path.exists(suite_path):
        summary = suite_summary(load_suite(suite_path))
        if summary:
            _plot_suite(summary, os.path.join(charts_dir, "suite_wall_time.png"))
            written.append(os.path.join(charts_dir, "suite_wall_time.png"))

    polyglot_by_setup = {}
    for setup, _, _ in SETUPS:
        stats = load_polyglot(
            os.path.join(results_dir, "polyglot", setup, "stats.txt")
        )
        if stats is not None:
            polyglot_by_setup[setup] = stats
    if polyglot_by_setup:
        written.append(
            _plot_polyglot(
                polyglot_by_setup, os.path.join(charts_dir, "polyglot_pass_rate.png")
            )
        )

    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--charts-dir", default="results/charts")
    args = parser.parse_args()
    for path in plot_all(args.results_dir, args.charts_dir):
        print(path)


if __name__ == "__main__":
    main()