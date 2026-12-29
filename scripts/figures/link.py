"""Both fallback rules against state latency, with and without the safety filter.

A line is the mean over all seed blocks, and its band goes from the smallest to
the largest block.

Source: writeup/data/link_study.json (scripts/link_study.py).

    uv run python scripts/figures/link.py
"""
import json

import style
from style import GREY, NEW_LAW, OLD_LAW, plt

LATENCY_MS = (0, 10, 20, 30, 40, 60, 80, 120)
ARMS = (("old_rule", OLD_LAW, "-", "old rule"), ("new_rule", NEW_LAW, "-", "new rule"),
        ("new_rule+filter", NEW_LAW, "--", "new rule + safety filter"))
DELTAS = (("new_rule - old_rule", NEW_LAW, "-", "new rule - old rule"),
          ("new_rule+filter - new_rule", "black", "--", "safety filter - no filter (new rule)"))


def main():
    style.apply()
    data = json.loads((style.ROOT / "writeup" / "data" / "link_study.json").read_text())
    fig, axes = plt.subplots(2, 2, figsize=(style.WIDTH, 4.6), sharex=True, sharey="row",
                             gridspec_kw={"height_ratios": [3, 2]})
    for col, game in enumerate(("assault", "escort")):
        levels = [data["games"][game][f"latency_{ms}ms"] for ms in LATENCY_MS]
        for row, key, series in ((0, "arms", ARMS), (1, "deltas", DELTAS)):
            ax = axes[row, col]
            value = "rate" if key == "arms" else "delta"
            for name, colour, ls, label in series:
                cells = [e[key][name] for e in levels]
                ax.plot(LATENCY_MS, [c[value] for c in cells], color=colour, ls=ls,
                        marker="o", ms=3, label=label)
                ax.fill_between(LATENCY_MS, [c["min"] for c in cells],
                                [c["max"] for c in cells], color=colour, alpha=0.15, lw=0)
        axes[0, col].set_title(f"({'ab'[col]}) {game}: defender win rate")
        axes[0, col].set_ylim(0, 1)
        axes[1, col].set_title(f"({'cd'[col]}) {game}: paired difference")
        axes[1, col].axhline(0, color=GREY, lw=0.8, ls=":")
        axes[1, col].set_xlabel("state latency [ms]")
    handles, labels = [], []
    for row in range(2):
        h, names = axes[row, 0].get_legend_handles_labels()
        handles += h
        labels += names
    fig.tight_layout()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=3)
    style.save(fig, "readme_latency")


if __name__ == "__main__":
    main()
