"""Headline figure: defender win rates and paired differences, with 95% intervals.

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
    """One dot and interval for each item: (value, (lo, hi), colour, text)."""
    for y, item in enumerate(items):
        if item is None:
            continue
        value, (lo, hi), colour, text = item
        ax.plot([lo, hi], [y, y], color=colour, lw=1.6)
        ax.plot(value, y, "o", color=colour, ms=5)
        # a negative difference has its label left of the interval, clear of the zero line
        left = value < 0
        ax.annotate(text, (lo if left else hi, y), xytext=(-5 if left else 5, 0),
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
        rows(rate, [(a["rate"], a["ci95"], c, f"{a['rate']:.3f}") if (a := section["arms"].get(k))
                    else None for k, _, c in ARMS], [label for _, label, _ in ARMS])
        rate.set_title(f"({'ab'[col]}) {game}: defender win rate")
        rate.set_xlim(0.3, 1.0)
        rows(delta, [(d["delta"], d["ci95"], c, f"{d['delta']:+.3f}")
                     if (d := section["deltas"].get(k)) else None for k, _, c in DELTAS],
             [label for _, label, _ in DELTAS])
        delta.axvline(0, color=GREY, lw=0.8, ls="--")
        delta.set_title(f"({'cd'[col]}) {game}: paired difference")
        delta.set_xlim(-0.3, 0.38)
    fig.tight_layout(h_pad=1.2)
    style.save(fig, "readme_headline")


if __name__ == "__main__":
    main()
