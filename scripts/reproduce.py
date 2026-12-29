"""Reproduce the headline: the old against the new scripted fallback law.

The defender law has a regime with no intercept. The old rule (``park``) holds a
gate point at the current position of the asset. The new rule (``adaptive``, the
default) pursues the threat if the asset is static, and guards the predicted
position of the asset if it moves. This script runs both rules in ``assault`` and
``escort`` on the same seeded starts, against the scripted attackers. It also
rebuilds the removed defender gate on top of the new rule, to measure what a
learned policy adds. It runs each arm on all the seed blocks of scripts/blocks.py.

    uv run python scripts/reproduce.py            # print the table, write JSON
    uv run python scripts/reproduce.py --check    # fail on a difference

Win counts are compared exactly with scripts/reproduce_expected.json. Use
--write-expected only after a change that moves these numbers on purpose.
Each value is the mean over the blocks, with the smallest and largest block.
Deltas are paired by episode, with an exact interval of at least 95% over all
episodes. Win rates have 95% Wilson intervals. There is no correction for
multiple comparisons.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pursuit_evasion  # noqa: F401  (OpenBLAS pin: before torch imports numpy)  # isort: skip
import torch
from stable_baselines3 import PPO

from pursuit_evasion.eval.scenarios import run_batch
from pursuit_evasion.scripted import default_controllers
from pursuit_evasion.scripted.base import RLController
from pursuit_evasion.scripted.defenders import GuardDefenders

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "analysis"))
from fallback_fill import FallbackFill  # noqa: E402  (the removed defender handover)

from blocks import BLOCKS, EPISODES, arm_summary, delta_summary  # noqa: E402

EXPECTED = ROOT / "scripts" / "reproduce_expected.json"

# arm -> (fallback rule, policy that gets the fallback regime, or None)
SCRIPTED_ARMS = {"old_law": ("park", None), "new_law": ("adaptive", None)}
ARMS = {
    "assault": {
        **SCRIPTED_ARMS,
        "new_law+gate": ("adaptive", "models/assault_dagger.zip"),
    },
    "escort": {
        **SCRIPTED_ARMS,
        "new_law+gate": ("adaptive", "models/escort_dagger.zip"),
        # behaviour clone (DAgger iteration 0), the exception in writeup section 7.3
        "new_law+gate_bc0": ("adaptive", "models/sphere_law/escort_dagger_it0.zip"),
    },
}
# (arm, baseline) pairs for the paired deltas
DELTAS = [("new_law", "old_law"), ("new_law+gate", "new_law"), ("new_law+gate_bc0", "new_law")]


def run_arm(cell):
    """Win flags for one (game, arm, seed block)."""
    game, name, seed0 = cell
    torch.set_num_threads(1)
    rule, policy_path = ARMS[game][name]
    law = GuardDefenders(fallback=rule)
    if policy_path is not None:
        policy = RLController(PPO.load(str(ROOT / policy_path), device="cpu"), name="policy")
        law = FallbackFill(law, policy)
    _, attackers = default_controllers(game)
    report = run_batch(law, attackers, EPISODES, seed0, game=game)
    return [bool(r.win) for r in report.records]


def measure(jobs):
    cells = [(g, name, s) for g, arms in ARMS.items() for name in arms for s in BLOCKS]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        wins = dict(zip(cells, pool.map(run_arm, cells), strict=True))
    result = {"blocks": list(BLOCKS), "episodes": EPISODES, "games": {}}
    for game, arms in ARMS.items():
        w = {name: [wins[game, name, s] for s in BLOCKS] for name in arms}
        result["games"][game] = {
            "arms": {name: arm_summary(v) for name, v in w.items()},
            "deltas": {f"{a} - {b}": delta_summary(w[a], w[b]) for a, b in DELTAS if a in w},
        }
    return result


def differences(result, expected):
    """Every exact-count mismatch between a run and the committed values."""
    def counts(r):
        out = {"blocks": r["blocks"], "episodes": r["episodes"]}
        for game, section in r["games"].items():
            for name, arm in section["arms"].items():
                out[f"{game} {name} wins"] = arm["wins"]
            for name, d in section["deltas"].items():
                out[f"{game} {name} gained/lost"] = [d["gained"], d["lost"]]
        return out

    got, want = counts(result), counts(expected)
    return [f"{k}: expected {want.get(k)}, got {got.get(k)}"
            for k in sorted(set(got) | set(want)) if got.get(k) != want.get(k)]


def label(name):
    """Printed name of an arm. The JSON keys keep "law"."""
    return name.replace("_law", "_rule")


def table(result):
    print(f"{len(result['blocks'])} seed blocks of {result['episodes']} paired episodes, "
          "scripted attackers")
    for game, section in result["games"].items():
        print(f"\n{game}: defender win rate, mean [smallest block, largest block]")
        for name, arm in section["arms"].items():
            print(f"  {label(name):<18} {arm['rate']:.3f} [{arm['min']:.3f}, {arm['max']:.3f}]")
        print("  paired difference, mean [blocks] (exact interval of the mean)")
        for name, d in section["deltas"].items():
            lo, hi = d["ci95"]
            note = "  includes no difference" if lo <= 0 <= hi else ""
            print(f"  {label(name):<28} {d['delta']:+.3f} [{d['min']:+.3f}, {d['max']:+.3f}] "
                  f"({lo:+.3f}, {hi:+.3f}){note}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="compare with the committed values")
    p.add_argument("--write-expected", action="store_true", help="update the committed values")
    p.add_argument("--out", type=Path, default=ROOT / "results" / "reproduce.json")
    p.add_argument("--jobs", type=int, default=2)
    args = p.parse_args(argv)
    if args.check and args.write_expected:
        p.error("--check and --write-expected exclude each other")

    result = measure(args.jobs)
    table(result)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"\nwrote {args.out}")
    if args.write_expected:
        EXPECTED.write_text(json.dumps(result, indent=2) + "\n")
        print(f"wrote {EXPECTED}")
    if args.check:
        bad = differences(result, json.loads(EXPECTED.read_text()))
        if bad:
            print("CHECK FAILED:\n  " + "\n  ".join(bad))
            return 1
        print("check OK: all win counts equal the committed values")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
