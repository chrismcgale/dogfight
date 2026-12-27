"""Diagram of the two fallback rules, drawn on real states from seeded episodes.

For each game: the first step, from seed 30000 upward, where a defender has no
intercept under the new rule and its attacker is more than 12 m from the asset.

    uv run python scripts/figures/rules.py
"""
import numpy as np
import style
from episodes import SEED0, run
from style import ASSET, ATTACKER, NEW_LAW, OLD_LAW, plt

from pursuit_evasion.scripted.defenders import GuardDefenders, time_to_asset


def first_fallback(game):
    for seed in range(SEED0, SEED0 + 200):
        ep = run(game, seed, "adaptive")
        for step, (view, flags) in enumerate(zip(ep.views, ep.in_fallback, strict=True)):
            law = GuardDefenders()
            assign = law._assign(view, view.asset_pos)
            for i in np.flatnonzero(flags):
                j = assign[i]
                if np.linalg.norm(view.opp_pos[j] - view.asset_pos) > 12.0:
                    return ep.seed, step, view, int(i), j
    raise RuntimeError("no fallback state found")


def arrow(ax, start, end, colour, ls="-"):
    ax.annotate("", xy=end, xytext=start,
                arrowprops={"arrowstyle": "->", "color": colour, "lw": 1.3, "ls": ls,
                            "shrinkA": 3, "shrinkB": 3})


def draw(ax, game):
    seed, step, view, i, j = first_fallback(game)
    law = GuardDefenders()
    me, att, asset = view.self_pos[i], view.opp_pos[j], view.asset_pos
    old_aim = law._gate_point(att, asset)
    moving = np.linalg.norm(view.asset_vel) > 1e-6
    if moving:
        t = min(time_to_asset(att, view.opp_vel[j], asset, view.opp_vmax), law.lead_horizon_s)
        guard = asset + view.asset_vel * t
        new_aim = law._gate_point(att, guard)
        ax.plot(*guard[:2], "D", mfc="white", mec=ASSET, ms=7, mew=1.4)
        ax.plot(*np.array([asset, guard])[:, :2].T, color=ASSET, ls=":", lw=1.2)
    else:
        new_aim = att
    ax.plot(*asset[:2], "D", color=ASSET, ms=7)
    ax.plot(*me[:2], "o", color="black", mfc="white", ms=7, mew=1.3)
    ax.plot(*att[:2], "s", color=ATTACKER, ms=6)
    velocity = view.opp_vel[j]
    if np.linalg.norm(velocity) > 1e-6:
        arrow(ax, att[:2], att[:2] + velocity[:2] * 0.6, ATTACKER)
    arrow(ax, me[:2], old_aim[:2], OLD_LAW, "--")
    arrow(ax, me[:2], new_aim[:2], NEW_LAW)
    ax.plot(*old_aim[:2], "+", color=OLD_LAW, ms=9, mew=1.6)
    if moving:
        ax.plot(*new_aim[:2], "+", color=NEW_LAW, ms=9, mew=1.6)
    ax.set_aspect("equal", adjustable="datalim")
    ax.margins(0.12)
    ax.set_xlabel("x [m]")
    kind = "moving convoy" if moving else "static asset"
    ax.set_title(f"({'a' if game == 'escort' else 'b'}) {game}, {kind} (seed {seed}, step {step})",
                 fontsize=9.5)


def main():
    style.apply()
    fig, axes = plt.subplots(1, 2, figsize=(style.WIDTH, 3.5))
    draw(axes[0], "escort")
    draw(axes[1], "assault")
    axes[0].set_ylabel("y [m]")
    line = plt.Line2D
    handles = [
        line([], [], color=OLD_LAW, ls="--"), line([], [], color=NEW_LAW),
        line([], [], color=ASSET, marker="D", ls=""),
        line([], [], color=ASSET, marker="D", mfc="white", ls=""),
        line([], [], color="black", marker="o", mfc="white", ls=""),
        line([], [], color=ATTACKER, marker="s", ls="")]
    fig.legend(handles, ["old rule: hold a gate point", "new rule", "asset now",
                         "asset when the threat arrives", "defender", "attacker and velocity"],
               loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.11))
    fig.tight_layout()
    style.save(fig, "readme_rules")


if __name__ == "__main__":
    main()
