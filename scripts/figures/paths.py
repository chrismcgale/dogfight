"""Small multiples: the same escort starts flown with the old and the new fallback rule.

Seed rule (fixed before the plot): from seed 30000, the first three seeds that the
new rule wins and the old rule loses, then the first seed with the opposite result.

    uv run python scripts/figures/paths.py
"""
import style
from episodes import find_seeds
from style import ASSET, ATTACKER, NEW_LAW, OLD_LAW, plt


def draw(ax, ep):
    colour = OLD_LAW if ep.fallback == "park" else NEW_LAW
    ax.plot(*ep.asset[:, :2].T, color=ASSET, lw=2.5, solid_capstyle="butt")
    ax.plot(*ep.asset[-1, :2], "D", color=ASSET, ms=5)
    for k in range(2):
        d = ep.defenders[:, k, :2]
        ax.plot(*d.T, color=colour, lw=1.1)
        ax.plot(*d[0], "o", color=colour, ms=4)
        # an attacker track stops at the step where it leaves the fight
        live = ep.alive[:, k]
        end = len(live) if live.all() else int(live.argmin()) + 1
        t = ep.attackers[:end, k, :2]
        ax.plot(*t.T, color=ATTACKER, lw=0.9, ls="--")
        ax.plot(*t[0], "s", color=ATTACKER, ms=3.5)
        if not live.all():
            ax.plot(*t[-1], "x", color=ATTACKER, ms=7, mew=1.6)
    ax.set_aspect("equal")
    ax.set_xlim(-46, -4)
    ax.set_ylim(-35, 35)


def main():
    style.apply()
    pairs = find_seeds("escort", lambda old, new: new.win and not old.win, 3)
    pairs += find_seeds("escort", lambda old, new: old.win and not new.win, 1)
    fig, axes = plt.subplots(2, len(pairs), figsize=(style.WIDTH, 4.6), sharex=True, sharey=True)
    for col, pair in enumerate(pairs):
        for row, ep in enumerate(pair):
            ax = axes[row, col]
            draw(ax, ep)
            law = "old" if ep.fallback == "park" else "new"
            result = "held" if ep.win else "breached"
            ax.set_title(f"({'abcdefgh'[row * len(pairs) + col]}) {law}, {ep.seed}: {result}",
                         fontsize=9)
    for ax in axes[1]:
        ax.set_xlabel("x [m]")
    for ax in axes[:, 0]:
        ax.set_ylabel("y [m]")
    line = plt.Line2D
    handles = [line([], [], color=OLD_LAW), line([], [], color=NEW_LAW),
               line([], [], color=ATTACKER, ls="--"), line([], [], color=ASSET, lw=2.5),
               line([], [], color=ATTACKER, marker="x", ls="", mew=1.6)]
    fig.legend(handles, ["defenders, old rule", "defenders, new rule", "attackers", "convoy",
                         "attacker stopped"], loc="lower center", ncol=5, fontsize=8.5,
               bbox_to_anchor=(0.5, -0.04), columnspacing=1.0, handlelength=1.6)
    fig.tight_layout()
    style.save(fig, "readme_paths")


if __name__ == "__main__":
    main()
