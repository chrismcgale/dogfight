"""How often each branch of the tag pursuer tree fires.

Runs the shipped gated stack of `tag` on the starts of the all-games table and
counts the branch of each live agent at each control step.

    uv run python scripts/gate_shares.py
"""
import json
from collections import Counter
from pathlib import Path

import pursuit_evasion  # noqa: F401  (OpenBLAS pin: before numpy)  # isort: skip
import torch

from pursuit_evasion.eval.games import build_controllers
from pursuit_evasion.eval.scenarios import run_batch
from pursuit_evasion.scripted import default_controllers

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "writeup" / "data" / "gate_shares.json"
SEED0 = 10_000
EPISODES = 200


def main():
    torch.set_num_threads(1)
    gate = build_controllers(ROOT / "models", "tag")["bt_gated"]
    gate.trace = True
    counts = Counter()
    act = gate.act

    def counted(view):
        action = act(view)
        counts.update(d["branch"] for d in gate.last_decisions)
        return action

    gate.act = counted
    _, evaders = default_controllers("tag")
    report = run_batch(gate, evaders, EPISODES, SEED0, game="tag")
    result = {"seed0": SEED0, "episodes": EPISODES,
              "wins": sum(r.win for r in report.records),
              "agent_steps": sum(counts.values()), "branches": dict(counts)}
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
