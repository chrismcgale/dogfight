"""Headline figure: defender win rates and paired differences over all seed blocks.

A large dot is the mean over the blocks, and each small dot is one block.

Source: scripts/reproduce_expected.json, which `scripts/reproduce.py --check` verifies.

    uv run python scripts/figures/headline.py
"""
import json

import style
from style import GATE, GATE_BC0, GREY, NEW_LAW, OLD_LAW, plt

ARMS = [("old_law", "old rule", OLD_LAW), ("new_law", "new rule", NEW_LAW),
        ("new_law+gate", "new rule + shipped gate", GATE),
        ("new_law+gate_bc0", "new rule + clone gate", GATE_BC0)]
DELTAS = [("new_law - old_law", "new rule - old rule", NEW_LAW),
          ("new_law+gate - new_law", "shipped gate - new rule", GATE),
          ("new_law+gate_bc0 - new_law", "clone gate - new rule", GATE_BC0)]


def rows(ax, items, labels):
    """One row for each item: (mean, value of each block, colour, text)."""
    for y, item in enumerate(items):
        if item is None:
            continue
        mean, blocks, colour, text = item
        # small fixed vertical offsets, so that equal blocks stay visible
        offsets = [0.3 * (i / (len(blocks) - 1) - 0.5) for i in range(len(blocks))]
        ax.plot(blocks, [y + d for d in offsets], "o", color=colour, ms=2.5, alpha=0.6, mew=0)
        ax.plot(mean, y, "o", color=colour, ms=6)
        # a negative mean has its label left of the dots, clear of the zero line
        left = mean < 0
        ax.annotate(text, (min(blocks) if left else max(blocks), y), xytext=(-6 if left else 6, 0),
                    textcoords="offset points", ha="right" if left else "left",
                    va="center", fontsize=8.5)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.tick_params(axis="y", length=0)


def main():
    style.apply()
    data = json.loads((style.ROOT / "scripts" / "reproduce_expected.json").read_text())
    fig, axes = plt.subplots(2, 2, figsize=(style.WIDTH, 3.9), sharey="row", sharex="row",
                             gridspec_kw={"height_ratios": [4, 3]})
    for col, game in enumerate(("assault", "escort")):
        section = data["games"][game]
        rate, delta = axes[0, col], axes[1, col]
        n = data["episodes"]
        rows(rate, [(a["rate"], [w / n for w in a["wins"]], c, f"{a['rate']:.3f}")
                    if (a := section["arms"].get(k))
                    else None for k, _, c in ARMS], [label for _, label, _ in ARMS])
        rate.set_title(f"({'ab'[col]}) {game}: defender win rate")
        rate.set_xlim(0.3, 1.0)
        rows(delta, [(d["delta"], d["blocks"], c, f"{d['delta']:+.3f}")
                     if (d := section["deltas"].get(k)) else None for k, _, c in DELTAS],
             [label for _, label, _ in DELTAS])
        delta.axvline(0, color=GREY, lw=0.8, ls="--")
        delta.set_title(f"({'cd'[col]}) {game}: paired difference")
        delta.set_xlim(-0.3, 0.38)
    fig.tight_layout(h_pad=1.2)
    style.save(fig, "readme_headline")


if __name__ == "__main__":
    main()
