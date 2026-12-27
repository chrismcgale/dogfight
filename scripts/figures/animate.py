"""The two README animations, drawn from seeded simulation runs.

readme_episode.gif: one escort episode with the new rule, in 3D. Seed: the first
from 30000 that the new rule holds with both attackers stopped.
readme_old_new.gif: the old and new rule from the same start, top view. Seed: the
first from 30000 that the new rule holds and the old rule loses.

Both play at half of real time.

    uv run python scripts/figures/animate.py
"""
import style
from episodes import find_seeds
from PIL import Image
from style import ASSET, ATTACKER, NEW_LAW, OLD_LAW, plt

SPEED = 0.5      # playback speed relative to the simulation
HOLD_MS = 1500   # pause on the last frame before the loop


def tracks(ep, step):
    """(positions so far, is stopped) for each attacker."""
    for k in range(2):
        live = ep.alive[: step + 1, k]
        end = len(live) if live.all() else int(live.argmin()) + 1
        yield ep.attackers[:end, k], not live.all()


def draw(ax, ep, step, dims):
    colour = OLD_LAW if ep.fallback == "park" else NEW_LAW

    def line(points, *args, **kwargs):
        ax.plot(*points[:, :dims].T, *args, **kwargs)

    line(ep.asset[: step + 1], color=ASSET, lw=2.5)
    line(ep.asset[step : step + 1], "D", color=ASSET, ms=7)
    for k in range(2):
        line(ep.defenders[: step + 1, k], color=colour, lw=1.2)
        line(ep.defenders[step : step + 1, k], "o", color=colour, ms=6)
    for t, stopped in tracks(ep, step):
        line(t, color=ATTACKER, lw=0.9, ls="--")
        line(t[-1:], "x" if stopped else "s", color=ATTACKER, ms=8 if stopped else 5, mew=1.6)


def legend(fig, colours):
    line = plt.Line2D
    handles = [line([], [], color=c, marker="o") for c, _ in colours]
    labels = [label for _, label in colours]
    handles += [line([], [], color=ATTACKER, ls="--", marker="s"),
                line([], [], color=ASSET, lw=2.5, marker="D"),
                line([], [], color=ATTACKER, ls="", marker="x", mew=1.6)]
    labels += ["attackers", "convoy", "attacker stopped"]
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), fontsize=9,
               columnspacing=1.0, handlelength=1.6)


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
    frames[len(frames) // 2].save(style.ROOT / "results" / "figure_preview" / f"{name}_mid.png")
    frames[-1].save(style.ROOT / "results" / "figure_preview" / f"{name}_end.png")


def episode_3d():
    (_, ep), = find_seeds("escort", lambda old, new: new.win and not new.alive[-1].any(), 1)
    fig = plt.figure(figsize=(7.2, 4.6), dpi=100)
    ax = fig.add_axes((0.0, 0.03, 0.96, 1.08), projection="3d")
    legend(fig, [(NEW_LAW, "defenders")])
    frames = []
    for step in range(ep.steps + 1):
        ax.clear()
        draw(ax, ep, step, 3)
        # light grey drop lines to the ground show the altitude
        for p in (*ep.defenders[step], *(t[-1] for t, _ in tracks(ep, step))):
            ax.plot([p[0], p[0]], [p[1], p[1]], [0, p[2]], color=style.LIGHT, lw=0.9, zorder=0)
            ax.plot([p[0]], [p[1]], [0], ".", color=style.LIGHT, ms=6, zorder=0)
        ax.set_xlim(-42, -6)
        ax.set_ylim(-32, 32)
        ax.set_zlim(0, 16)
        ax.set_box_aspect((36, 64, 24), zoom=1.05)  # altitude is stretched 1.5 times
        ax.view_init(elev=28, azim=-38)
        ax.set_xlabel("x [m]")
        ax.set_ylabel("y [m]")
        ax.set_zlabel("z [m]")
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.set_pane_color((1, 1, 1, 1))
        ax.grid(False)
        fig.suptitle(f"escort, seed {ep.seed}, t = {step * ep.dt:.1f} s (shown at half speed)",
                     fontsize=10, y=0.97)
        frames.append(frame(fig))
    plt.close(fig)
    save_gif(frames, ep.dt, "readme_episode")


def old_new():
    (old, new), = find_seeds("escort", lambda old, new: new.win and not old.win, 1)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 4.6), dpi=100, sharey=True)
    fig.subplots_adjust(left=0.09, right=0.98, bottom=0.2, top=0.86, wspace=0.08)
    legend(fig, [(OLD_LAW, "old rule"), (NEW_LAW, "new rule")])
    frames = []
    last = max(old.steps, new.steps)
    for step in range(last + 1):
        for ax, ep, label in zip(axes, (old, new), ("(a) old rule", "(b) new rule"), strict=True):
            ax.clear()
            here = min(step, ep.steps)
            draw(ax, ep, here, 2)
            ax.set_aspect("equal")
            ax.set_xlim(-42, -8)
            ax.set_ylim(-33, 33)
            ax.set_xlabel("x [m]")
            result = "" if step < ep.steps else (": held" if ep.win else ": breached")
            ax.set_title(label + result)
        axes[0].set_ylabel("y [m]")
        fig.suptitle(f"escort, seed {old.seed}, t = {step * old.dt:.1f} s (shown at half speed)",
                     fontsize=10)
        frames.append(frame(fig))
    plt.close(fig)
    save_gif(frames, old.dt, "readme_old_new")


def main():
    style.apply()
    plt.rcParams["savefig.bbox"] = None
    episode_3d()
    old_new()


if __name__ == "__main__":
    main()
