"""The two fallback rules through a delayed and noisy link.

Arms: the scripted defender law with the old rule, with the new rule, and with
the new rule under the safety filter. Levels: state latency alone, then the four
whole-rig presets of env/link.py. Each arm at a level gets the same starts and
the same link noise, so the differences are paired. The attackers fly on a
perfect link.

    uv run python scripts/link_study.py            # measure and write the data file
    uv run python scripts/link_study.py --check    # fail on a different win count
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pursuit_evasion  # noqa: F401  (OpenBLAS pin: before numpy)  # isort: skip
from pursuit_evasion.env.games import make_game
from pursuit_evasion.env.link import PRESETS, LinkedController, LinkProfile
from pursuit_evasion.eval.robustness import paired_delta, wilson
from pursuit_evasion.eval.scenarios import run_batch
from pursuit_evasion.safety import ShieldedController
from pursuit_evasion.scripted import default_controllers
from pursuit_evasion.scripted.defenders import GuardDefenders

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "writeup" / "data" / "link_study.json"
GAMES = ("assault", "escort")
SEED0 = 30_000      # the seed block of scripts/reproduce.py
LINK_SEED = 4242    # the default of pe-robust
EPISODES = 200
LATENCY_MS = (0, 10, 20, 30, 40, 60, 80, 120)
ARMS = {"old_rule": ("park", False), "new_rule": ("adaptive", False),
        "new_rule+filter": ("adaptive", True)}
DELTAS = (("new_rule", "old_rule"), ("new_rule+filter", "new_rule"))


def profiles():
    out = {f"latency_{ms}ms": LinkProfile(name=f"latency_{ms}ms", obs_latency_s=ms / 1000)
           for ms in LATENCY_MS}
    out.update(PRESETS)
    return out


def run_cell(cell):
    """Win flags for one (game, level, arm)."""
    game, level, arm = cell
    rule, shielded = ARMS[arm]
    law = GuardDefenders(fallback=rule)
    if shielded:
        law = ShieldedController(law)
    spec = make_game(game)
    dt = spec.arena.timestep * spec.episode.control_repeat
    linked = LinkedController(law, profiles()[level], seed=LINK_SEED, dt=dt)
    _, attackers = default_controllers(game)
    report = run_batch(linked, attackers, EPISODES, SEED0, game=game)
    return [bool(r.win) for r in report.records]


def measure(jobs):
    cells = [(g, level, arm) for g in GAMES for level in profiles() for arm in ARMS]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        wins = dict(zip(cells, pool.map(run_cell, cells), strict=True))
    result = {"seed0": SEED0, "link_seed": LINK_SEED, "episodes": EPISODES, "games": {}}
    for game in GAMES:
        section = result["games"][game] = {}
        for level in profiles():
            entry = section[level] = {"arms": {}, "deltas": {}}
            for arm in ARMS:
                w = wins[game, level, arm]
                entry["arms"][arm] = {"wins": sum(w), "rate": sum(w) / len(w),
                                      "ci95": list(wilson(sum(w), len(w)))}
            for arm, base in DELTAS:
                d = paired_delta(wins[game, level, arm], wins[game, level, base])
                entry["deltas"][f"{arm} - {base}"] = {"delta": d["delta"],
                                                      "ci95": [d["lo"], d["hi"]]}
    return result


def counts(result):
    return {(game, level, arm): a["wins"]
            for game, section in result["games"].items()
            for level, entry in section.items() for arm, a in entry["arms"].items()}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="compare with the data file")
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args(argv)
    result = measure(args.jobs)
    for game, section in result["games"].items():
        print(f"\n{game}: defender win rate, n = {EPISODES}")
        print(f"  {'level':<16}" + "".join(f"{a:>17}" for a in ARMS))
        for level, entry in section.items():
            print(f"  {level:<16}" + "".join(f"{entry['arms'][a]['rate']:>17.3f}" for a in ARMS))
    if args.check:
        ok = counts(result) == counts(json.loads(DATA.read_text()))
        print("\ncheck OK" if ok else "\nCHECK FAILED: a win count differs")
        return 0 if ok else 1
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(result, indent=1) + "\n")
    print(f"\nwrote {DATA.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
