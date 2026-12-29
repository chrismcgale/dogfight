"""The seed blocks of the study, and the summary of one cell over all blocks.

A block is 200 consecutive seeds. A gain can differ by a factor of four between
blocks, so each published number is the mean over all blocks, with the smallest
and the largest block beside it.
"""
from pursuit_evasion.eval.robustness import exact_paired_interval, wilson

# The first two blocks also selected the rule and the policies (writeup 7.4).
BLOCKS = (10_000, 110_000, 30_000, 40_000, 50_000, 60_000, 70_000, 80_000)
EPISODES = 200


def arm_summary(per_block):
    """``per_block``: one list of win flags for each block."""
    counts = [sum(w) for w in per_block]
    n = sum(len(w) for w in per_block)
    rates = [sum(w) / len(w) for w in per_block]
    return {"wins": counts, "rate": sum(counts) / n, "min": min(rates), "max": max(rates),
            "ci95": list(wilson(sum(counts), n))}


def delta_summary(arm, base):
    """Paired difference: mean over all episodes, spread over blocks, exact interval."""
    gained = [sum(a > b for a, b in zip(x, y, strict=True)) for x, y in zip(arm, base, strict=True)]
    lost = [sum(a < b for a, b in zip(x, y, strict=True)) for x, y in zip(arm, base, strict=True)]
    n = sum(len(w) for w in arm)
    blocks = [(g - d) / len(w) for g, d, w in zip(gained, lost, arm, strict=True)]
    return {"delta": (sum(gained) - sum(lost)) / n, "blocks": blocks, "min": min(blocks),
            "max": max(blocks), "gained": sum(gained), "lost": sum(lost),
            "ci95": list(exact_paired_interval(sum(gained), sum(lost), n))}
