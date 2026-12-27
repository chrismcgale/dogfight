"""Reproduce the headline: the old against the new scripted fallback law.

The defender law has a regime with no intercept. The old rule (``park``) holds a
gate point at the current position of the asset. The new rule (``adaptive``, the
default) pursues the threat if the asset is static, and guards the predicted
position of the asset if it moves. This script runs both rules in ``assault`` and
``escort`` on the same seeded starts, against the scripted attackers. It also
rebuilds the removed defender gate on top of the new rule, to measure what a
learned policy adds.

    uv run python scripts/reproduce.py            # print the table, write JSON
    uv run python scripts/reproduce.py --check    # fail on a difference

Win counts are compared exactly with scripts/reproduce_expected.json. Use
--write-expected only after a change that moves these numbers on purpose.
Deltas are paired by episode, with 95% paired-bootstrap intervals. Win rates
have 95% Wilson intervals. There is no correction for multiple comparisons.
"""
import argparse
import json
import sys
from pathlib import Path

import pursuit_evasion  # noqa: F401  (OpenBLAS pin: before torch imports numpy)  # isort: skip
import torch
from stable_baselines3 import PPO

from pursuit_evasion.eval.robustness import paired_delta, wilson
from pursuit_evasion.eval.scenarios import run_batch
from pursuit_evasion.scripted import default_controllers
from pursuit_evasion.scripted.base import RLController
from pursuit_evasion.scripted.defenders import GuardDefenders

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "analysis"))
from fallback_fill import FallbackFill  # noqa: E402  (the removed defender handover)

EXPECTED = ROOT / "scripts" / "reproduce_expected.json"
SEED0 = 30_000  # the confirmation block of writeup section 7.4
EPISODES = 200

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


def run_arm(game, rule, policy_path):
    law = GuardDefenders(fallback=rule)
    if policy_path is not None:
        policy = RLController(PPO.load(str(ROOT / policy_path), device="cpu"), name="policy")
        law = FallbackFill(law, policy)
    _, attackers = default_controllers(game)
    report = run_batch(law, attackers, EPISODES, SEED0, game=game)
    return [bool(r.win) for r in report.records]


def measure():
    result = {"seed0": SEED0, "episodes": EPISODES, "games": {}}
    for game, arms in ARMS.items():
        wins = {name: run_arm(game, *spec) for name, spec in arms.items()}
        section = {"arms": {}, "deltas": {}}
        for name, w in wins.items():
            lo, hi = wilson(sum(w), len(w))
            section["arms"][name] = {
                "wins": sum(w), "rate": sum(w) / len(w), "ci95": [lo, hi]}
        for arm, base in DELTAS:
            if arm in wins:
                d = paired_delta(wins[arm], wins[base])
                section["deltas"][f"{arm} - {base}"] = {
                    "delta": d["delta"], "ci95": [d["lo"], d["hi"]],
                    "gained": sum(a > b for a, b in zip(wins[arm], wins[base], strict=True)),
                    "lost": sum(a < b for a, b in zip(wins[arm], wins[base], strict=True)),
                }
        result["games"][game] = section
    return result


def differences(result, expected):
    """Every exact-count mismatch between a run and the committed values."""
    def counts(r):
        out = {"seed0": r["seed0"], "episodes": r["episodes"]}
        for game, section in r["games"].items():
            for name, arm in section["arms"].items():
                out[f"{game} {name} wins"] = arm["wins"]
            for name, d in section["deltas"].items():
                out[f"{game} {name} gained/lost"] = (d["gained"], d["lost"])
        return out

    got, want = counts(result), counts(expected)
    return [f"{k}: expected {want.get(k)}, got {got.get(k)}"
            for k in sorted(set(got) | set(want)) if got.get(k) != want.get(k)]


def label(name):
    """Printed name of an arm. The JSON keys keep "law"."""
    return name.replace("_law", "_rule")


def table(result):
    print(f"seeds {result['seed0']}-{result['seed0'] + result['episodes'] - 1}, "
          f"n = {result['episodes']} paired episodes per game, scripted attackers")
    for game, section in result["games"].items():
        print(f"\n{game}: defender win rate [95% Wilson]")
        for name, arm in section["arms"].items():
            lo, hi = arm["ci95"]
            print(f"  {label(name):<18} {arm['rate']:.3f} [{lo:.3f}, {hi:.3f}]")
        print("  paired difference [95% bootstrap]")
        for name, d in section["deltas"].items():
            lo, hi = d["ci95"]
            note = "  (interval includes no difference)" if lo <= 0 <= hi else ""
            print(f"  {label(name):<28} {d['delta']:+.3f} [{lo:+.3f}, {hi:+.3f}]{note}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="compare with the committed values")
    p.add_argument("--write-expected", action="store_true", help="update the committed values")
    p.add_argument("--out", type=Path, default=ROOT / "results" / "reproduce.json")
    args = p.parse_args(argv)
    if args.check and args.write_expected:
        p.error("--check and --write-expected exclude each other")

    torch.set_num_threads(1)
    result = measure()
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
