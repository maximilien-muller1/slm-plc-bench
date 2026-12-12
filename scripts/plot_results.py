"""README charts, computed from recorded results (no model is called).

Example: python -m scripts.plot_results results/*.jsonl
Writes docs/success_by_model.png and docs/cost_per_success.png, plus a -dark variant of each
(the README picks one according to GitHub's light or dark theme).
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                                  # no window: write PNG files
import matplotlib.pyplot as plt

from scripts.cascade import load_records
from slm_plc_bench.cascade import run_cascade
from slm_plc_bench.metrics import wilson_interval

THEMES = {                                             # palettes checked for colour blindness and contrast
    "light": {"bg": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e7e7e7", "axis": "#c2c2c2",
              "zero": "#257de0", "few": "#f47230"},
    "dark": {"bg": "#0d1117", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#303030", "axis": "#474747",
             "zero": "#338ced", "few": "#e76624"},
}
LOCAL = ["qwen-1.5b", "qwen-7b", "qwen-14b", "qwen-32b"]
CLOUD = ["claude-haiku", "claude-sonnet"]
NAMES = {"qwen-1.5b": "Qwen 1.5B", "qwen-7b": "Qwen 7B", "qwen-14b": "Qwen 14B", "qwen-32b": "Qwen 32B",
         "claude-haiku": "Claude Haiku", "claude-sonnet": "Claude Sonnet"}


def rate(runs: dict) -> tuple[float, float, float, int]:
    """Success rate, Wilson bounds and number of runs."""
    n = len(runs)
    s = sum(r["passed"] for r in runs.values())
    low, high = wilson_interval(s, n)
    return s / n, low, high, n


def style(ax, t):
    """Quiet axes: thin horizontal grid, no frame."""
    ax.set_facecolor(t["bg"])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(t["axis"])
    ax.tick_params(colors=t["ink2"], labelsize=9, length=0)
    ax.grid(axis="y", color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def success_chart(runs: dict, t: dict, path: Path) -> None:
    """Success by model, zero-shot and few-shot, with 95 % confidence intervals."""
    models = [m for m in LOCAL + CLOUD if f"{m} single" in runs]
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150, facecolor=t["bg"])
    style(ax, t)
    width = 0.36
    for i, model in enumerate(models):
        for key, offset, color, label in ((f"{model} single", -width / 2, t["zero"], "Zero-shot prompt"),
                                          (f"{model} single-fewshot", width / 2, t["few"], "Few-shot prompt")):
            if key not in runs:
                continue
            x = i + (offset if f"{model} single-fewshot" in runs else 0)
            p, low, high, n = rate(runs[key])
            ax.bar(x, p * 100, width, color=color, edgecolor=t["bg"], linewidth=2,
                   label=label if i == 0 else None)
            ax.errorbar(x, p * 100, yerr=[[(p - low) * 100], [(high - p) * 100]], fmt="none",
                        ecolor=t["ink2"], elinewidth=1, capsize=3)
            ax.text(x, high * 100 + 2, f"{p:.0%}", ha="center", va="bottom", fontsize=8, color=t["ink"])
    ax.axvline(len([m for m in models if m in LOCAL]) - 0.5, color=t["axis"], linewidth=1, linestyle=":")
    ax.set_xticks(range(len(models)), [NAMES[m] for m in models])
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])
    ax.set_title("Task success (local models | cloud models), 95 % confidence intervals",
                 color=t["ink"], fontsize=11, loc="left")
    n = next(iter(runs.values()))
    ax.text(0, -0.16, f"{len(n)} runs per bar. Source: scripts/plot_results.py", transform=ax.transAxes,
            fontsize=8, color=t["ink2"])
    legend = ax.legend(frameon=False, fontsize=9, loc="upper left")
    for text in legend.get_texts():
        text.set_color(t["ink2"])
    fig.tight_layout()
    fig.savefig(path, facecolor=t["bg"])
    plt.close(fig)


def cost_chart(runs: dict, t: dict, path: Path) -> None:
    """Cost per solved task: cloud alone vs local-to-cloud cascades (tests trigger)."""
    rows = []
    for cloud in CLOUD:
        key = f"{cloud} single"
        if key in runs:
            s = sum(r["passed"] for r in runs[key].values())
            cost = sum(r["cost_usd"] for r in runs[key].values())
            rows.append((f"{NAMES[cloud]} alone", cost / s * 1000 if s else 0, s / len(runs[key]), 1.0))
    if "claude-haiku single" in runs:
        for local in ("qwen-32b single", "qwen-32b single-fewshot"):
            if local in runs:
                c = run_cascade(runs[local], runs["claude-haiku single"], "tests")
                name = "Qwen 32B" + (" few-shot" if "fewshot" in local else "") + " → Haiku"
                rows.append((name, c["cost_per_success_usd"] * 1000, c["success"], c["escalation_rate"]))
    rows.sort(key=lambda r: r[1])
    fig, ax = plt.subplots(figsize=(8, 0.6 * len(rows) + 1.4), dpi=150, facecolor=t["bg"])
    style(ax, t)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=t["grid"], linewidth=0.8)
    for i, (name, cost, success, cloud_share) in enumerate(rows):
        ax.barh(i, cost, 0.55, color=t["zero"], edgecolor=t["bg"], linewidth=2)
        ax.text(cost, i, f"  ${cost:.2f} · {success:.0%} success · {cloud_share:.0%} sent to cloud",
                va="center", fontsize=8, color=t["ink"])
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], color=t["ink"])
    ax.set_xlim(0, max(r[1] for r in rows) * 1.9)
    ax.set_xlabel("Cloud cost per 1,000 solved tasks ($)", color=t["ink2"], fontsize=9)
    ax.set_title("Cost per solved task: cloud alone vs local → cloud cascade", color=t["ink"], fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(path, facecolor=t["bg"])
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--out", default="docs")
    args = parser.parse_args()
    runs = load_records(args.files)
    out = Path(args.out)
    out.mkdir(exist_ok=True)
    for theme, t in THEMES.items():
        suffix = "" if theme == "light" else "-dark"
        success_chart(runs, t, out / f"success_by_model{suffix}.png")
        cost_chart(runs, t, out / f"cost_per_success{suffix}.png")
    print(f"Charts written to {out}/")


if __name__ == "__main__":
    main()
