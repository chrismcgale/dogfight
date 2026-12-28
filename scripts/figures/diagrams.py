"""Two diagrams: the tag gate tree (read from the XML that the C++ runtime loads) and
the two runtimes with the points where the parity check compares them.

    uv run python scripts/figures/diagrams.py
"""
import json
import re
import xml.etree.ElementTree as ET

import style
from matplotlib.patches import FancyBboxPatch
from style import GREY, LIGHT, plt


def box(ax, x, y, w, h, text, fill="white", size=8.5):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, fc=fill, ec="black", lw=0.7,
                                boxstyle="round,pad=0,rounding_size=0.08"))
    ax.text(x, y, text, ha="center", va="center", fontsize=size, linespacing=1.25)


def arrow(ax, start, end, ls="-", head="->"):
    ax.annotate("", xy=end, xytext=start,
                arrowprops={"arrowstyle": head, "color": "black", "lw": 0.8, "ls": ls,
                            "shrinkA": 0, "shrinkB": 0})


def words(name):
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)


def read_tree(path):
    """(condition, mode) for each branch, in order, then the default mode."""
    root = ET.parse(path).getroot()
    fallback = root.find("BehaviorTree/Fallback")
    branches, default = [], None
    for child in fallback:
        if child.tag == "Sequence":
            condition, action = list(child)
            branches.append((condition.tag, action.get("mode")))
        else:
            default = child.get("mode")
    return branches, default


def gate_trees():
    """The tag pursuer tree from its XML, with the measured share of each branch.

    The two defence trees give every branch to the scripted law, so they are not drawn.
    """
    branches, default = read_tree(style.ROOT / "cpp" / "trees" / "gate_pursuers.xml")
    shares = json.loads((style.ROOT / "writeup" / "data" / "gate_shares.json").read_text())
    names = [re.sub(r"(?<=[a-z])(?=[A-Z])", "_", c).lower() for c, _ in branches] + ["default"]
    rows = [(words(c), m) for c, m in branches] + [("default", default)]
    fig, ax = plt.subplots(figsize=(style.WIDTH, 3.1))
    ax.set_xlim(0, 12)
    ax.set_ylim(-len(rows) - 0.1, 1.1)
    ax.axis("off")
    box(ax, 2.6, 0.55, 4.6, 0.75, "selector: first branch that holds", size=10)
    ax.text(10.9, 0.55, "share of agent-steps", ha="center", va="center", fontsize=10)
    ax.plot([0.5, 0.5], [0.17, -len(rows) + 0.5], color="black", lw=0.8)
    for k, ((condition, mode), name) in enumerate(zip(rows, names, strict=True)):
        y = -k - 0.5
        arrow(ax, (0.5, y), (1.1, y))
        box(ax, 3.3, y, 4.4, 0.7, condition, size=10)
        arrow(ax, (5.5, y), (6.6, y))
        box(ax, 7.9, y, 2.6, 0.7, "policy" if mode == "rl" else "scripted law",
            fill=LIGHT if mode == "rl" else "white", size=10)
        share = shares["branches"].get(name, 0) / shares["agent_steps"]
        ax.text(10.9, y, f"{share:.0%}", ha="center", va="center", fontsize=10)
    style.save(fig, "readme_gate_tag")


def runtimes():
    fig, ax = plt.subplots(figsize=(style.WIDTH, 3.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    stages = ["scripted law", "gate", "policy (ONNX)", "safety filter", "MuJoCo step"]
    xs = [1.25 + 2.3 * k for k in range(len(stages))]
    for y, title, names in (
            (4.9, "Python (research)", ["NumPy", "py_trees", "onnxruntime", "safety.py",
                                        "mujoco"]),
            (1.3, "C++ (runtime)", ["scripted.cpp", "BehaviorTree.CPP", "ONNX Runtime",
                                    "safety.hpp", "MuJoCo C API"])):
        ax.text(0.2, y + 0.9, title, fontsize=10, ha="left")
        for k, (x, stage, name) in enumerate(zip(xs, stages, names, strict=True)):
            box(ax, x, y, 2.04, 0.95, f"{stage}\n{name}", size=8)
            if k:
                arrow(ax, (xs[k - 1] + 1.02, y), (x - 1.02, y))
    box(ax, 6, 3.1, 10.8, 0.95,
        "parity check, same five starts in both runtimes: win, steps, policy ticks and filter "
        "counts equal;\ntrajectory checksum within 1e-4",
        fill=LIGHT)
    arrow(ax, (xs[-1], 4.42), (xs[-1], 3.58), ls="--")  # the outputs of the whole loop
    arrow(ax, (xs[-1], 1.78), (xs[-1], 2.62), ls="--")
    ax.text(6, 0.2, "both load the same arena XML, policy file and libmujoco; "
            "the gate tree exists twice (Python code, XML)",
            ha="center", fontsize=8.5, color=GREY)
    style.save(fig, "readme_runtimes")


def main():
    style.apply()
    gate_trees()
    runtimes()


if __name__ == "__main__":
    main()
