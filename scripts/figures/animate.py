"""The two README animations, drawn from seeded simulation runs.

readme_old_new.gif: the old and the new rule from one escort start. Seed: the
first from 30000 that the new rule holds and the old rule loses.
readme_episode.gif: one assault episode with the new rule, from above and from
the side. Seed: the first from 30000 that the new rule holds with both
attackers stopped.

Each panel puts y along the page, because the action is wide. Both animations
play at one third of real time.

    uv run python scripts/figures/animate.py
"""
import style
from episodes import find_seeds
from matplotlib.patches import Circle
from PIL import Image
from style import ASSET, ATTACKER, NEW_LAW, OLD_LAW, plt

SPEED = 1 / 3    # playback speed relative to the simulation
HOLD_MS = 2000   # pause on the last frame before the loop
KILL_M = 1.4     # capture radius of the defence games


def draw(ax, ep, step, up):
    """One orthographic view: y along the page, axis `up` (0 = x, 2 = z) upward."""
    colour = OLD_LAW if ep.fallback == "park" else NEW_LAW

    def line(points, *args, **kwargs):
        ax.plot(points[:, 1], points[:, up], *args, **kwargs)

    static = (ep.asset == ep.asset[0]).all()
    if not static:
        line(ep.asset[: step + 1], color=ASSET, lw=4, solid_capstyle="round")
    line(ep.asset[step : step + 1], "D", color=ASSET, ms=13)
    for k in range(2):
        line(ep.defenders[: step + 1, k], color=colour, lw=2.6)
        line(ep.defenders[step : step + 1, k], "o", color=colour, ms=13)
    for k in range(2):
        live = ep.alive[: step + 1, k]
        end = len(live) if live.all() else int(live.argmin()) + 1
        track = ep.attackers[:end, k]
        line(track, color=ATTACKER, lw=1.6, ls="--")
        if live.all():
            line(track[-1:], "s", color=ATTACKER, ms=11)
        else:
            ax.add_patch(Circle((track[-1, 1], track[-1, up]), KILL_M, fill=False, lw=1.2))
            line(track[-1:], "x", color=ATTACKER, ms=15, mew=3)


def legend(fig, colours, asset_label):
    line = plt.Line2D
    handles = [line([], [], color=c, marker="o", ms=9, lw=2.6) for c, _ in colours]
    labels = [label for _, label in colours]
    handles += [line([], [], color=ATTACKER, ls="--", marker="s", ms=8),
                line([], [], color=ASSET, marker="D", ms=9, ls=""),
                line([], [], color=ATTACKER, ls="", marker="x", ms=10, mew=2.5)]
    labels += ["attackers", asset_label, "stopped (circle: 1.4 m)"]
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), fontsize=11,
               columnspacing=0.9, handlelength=1.5, handletextpad=0.5)


def frame(fig):
    fig.canvas.draw()
    return Image.frombytes("RGBA", fig.canvas.get_width_height(),
                           bytes(fig.canvas.buffer_rgba())).convert("RGB")


def save_gif(frames, dt, name):
    out = style.FIGDIR / f"{name}.gif"
    ms = round(dt / SPEED * 100) * 10  # GIF stores delays in 10 ms units
    palette = frames[-1].quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    # median cut returns an off-white background: make near-white entries pure white
    rgb = palette.getpalette()
    for i in range(0, len(rgb), 3):
        if min(rgb[i : i + 3]) >= 248:
            rgb[i : i + 3] = [255, 255, 255]
    palette.putpalette(rgb)
    images = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    durations = [ms] * (len(images) - 1) + [HOLD_MS]
    images[0].save(out, save_all=True, append_images=images[1:], duration=durations, loop=0,
                   optimize=True)
    print(f"wrote {out.relative_to(style.ROOT)}: {sum(durations) / 1000:.1f} s, "
          f"{out.stat().st_size / 1e6:.2f} MB")
    preview = style.ROOT / "results" / "figure_preview"
    preview.mkdir(parents=True, exist_ok=True)
    frames[len(frames) // 2].save(preview / f"{name}_mid.png")
    frames[-1].save(preview / f"{name}_end.png")


def old_new():
    (old, new), = find_seeds("escort", lambda old, new: new.win and not old.win, 1)
    fig, axes = plt.subplots(2, 1, figsize=(8, 7.8), dpi=100, sharex=True)
    fig.subplots_adjust(left=0.09, right=0.98, bottom=0.14, top=0.91, hspace=0.14)
    legend(fig, [(OLD_LAW, "old rule"), (NEW_LAW, "new rule")], "convoy")
    frames = []
    for step in range(max(old.steps, new.steps) + 1):
        for ax, ep, label in zip(axes, (old, new), ("(a) old rule", "(b) new rule"), strict=True):
            ax.clear()
            here = min(step, ep.steps)
            draw(ax, ep, here, 0)
            ax.set_xlim(-32, 29)
            ax.set_ylim(-35, -11)
            ax.set_aspect("equal")
            ax.set_ylabel("x [m]")
            end = ": convoy held" if ep.win else ": convoy hit"
            ax.set_title(label + (end if step >= ep.steps else ""), fontsize=13)
        axes[1].set_xlabel("y [m]")
        fig.suptitle(f"escort, seed {old.seed}, t = {step * old.dt:.1f} s (one third speed)",
                     fontsize=12, y=0.985)
        frames.append(frame(fig))
    plt.close(fig)
    save_gif(frames, old.dt, "readme_old_new")


def episode():
    (_, ep), = find_seeds("assault", lambda old, new: new.win and not new.alive[-1].any(), 1)
    fig, (top, side) = plt.subplots(2, 1, figsize=(8, 6.0), dpi=100, sharex=True,
                                    gridspec_kw={"height_ratios": [22, 14]})
    fig.subplots_adjust(left=0.09, right=0.98, bottom=0.18, top=0.89, hspace=0.2)
    legend(fig, [(NEW_LAW, "defenders")], "asset")
    frames = []
    for step in range(ep.steps + 1):
        for ax, up, label, limits in ((top, 0, "(a) from above", (-6, 16)),
                                      (side, 2, "(b) from the side", (0, 14))):
            ax.clear()
            draw(ax, ep, step, up)
            ax.set_xlim(-30, 34)
            ax.set_ylim(*limits)
            ax.set_aspect("equal", adjustable="box")
            ax.set_title(label, fontsize=13)
        top.set_ylabel("x [m]")
        side.set_ylabel("z [m]")
        side.set_xlabel("y [m]")
        fig.suptitle(f"assault, seed {ep.seed}, t = {step * ep.dt:.1f} s (one third speed)",
                     fontsize=12, y=0.985)
        frames.append(frame(fig))
    plt.close(fig)
    save_gif(frames, ep.dt, "readme_episode")


def main():
    style.apply()
    plt.rcParams.update({"savefig.bbox": None, "xtick.labelsize": 11, "ytick.labelsize": 11,
                         "axes.labelsize": 12})
    old_new()
    episode()


if __name__ == "__main__":
    main()
