"""One style for every README figure: white panel, serif (STIX) text, thin black axes.

One colour for each law or team in all figures (Okabe-Ito).
"""
from pathlib import Path

import pursuit_evasion  # noqa: F401  (OpenBLAS pin: before matplotlib imports numpy)  # isort: skip
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIGDIR = ROOT / "writeup" / "figures"

OLD_LAW = "#D55E00"     # defenders with the old `park` fallback
NEW_LAW = "#0072B2"     # defenders with the `adaptive` fallback
GATE = "#E69F00"        # new rule + shipped DAgger policy in the fallback regime
GATE_BC0 = "#CC79A7"    # new rule + behaviour clone (DAgger iteration 0)
ATTACKER = "black"
ASSET = "#009E73"       # the defended asset (static) or the convoy
GREY = "#7f7f7f"
LIGHT = "#d9d9d9"

WIDTH = 7.2  # [in]


def apply():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "font.size": 10,
        "axes.titlesize": 10,
        "axes.titlelocation": "left",
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "legend.frameon": False,
        "lines.linewidth": 0.9,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.05,
        "svg.hashsalt": "pursuit-evasion",  # same input, same file
    })


def save(fig, name):
    FIGDIR.mkdir(parents=True, exist_ok=True)
    out = FIGDIR / f"{name}.svg"
    fig.savefig(out, metadata={"Date": None})
    # a PNG copy for a quick look, when asked for
    preview = ROOT / "results" / "figure_preview"
    preview.mkdir(parents=True, exist_ok=True)
    fig.savefig(preview / f"{name}.png", dpi=130)
    plt.close(fig)
    print(f"wrote {out.relative_to(ROOT)}")
