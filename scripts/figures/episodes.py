"""Run one seeded defence episode and record the positions at each control step."""
from dataclasses import dataclass

import pursuit_evasion  # noqa: F401  (OpenBLAS pin: before numpy)  # isort: skip
import numpy as np

from pursuit_evasion.env.core import PursuitEvasionCore
from pursuit_evasion.env.games import make_game
from pursuit_evasion.scripted import default_controllers
from pursuit_evasion.scripted.defenders import GuardDefenders

SEED0 = 30_000  # the seed block of scripts/reproduce.py


@dataclass
class Episode:
    game: str
    seed: int
    fallback: str
    dt: float
    defenders: np.ndarray        # [steps+1, 2, 3]
    attackers: np.ndarray        # [steps+1, 2, 3]
    alive: np.ndarray            # [steps+1, 2] attackers still in the fight
    asset: np.ndarray            # [steps+1, 3]
    in_fallback: list            # per step, per defender: the law had no intercept
    views: list                  # defender view before each step
    win: bool

    @property
    def steps(self):
        return len(self.defenders) - 1


def run(game, seed, fallback):
    core = PursuitEvasionCore(seed=seed, game=make_game(game))
    law = GuardDefenders(fallback=fallback)
    _, raid = default_controllers(game)
    pv, ev = core.reset(seed=seed)
    law.reset()
    raid.reset()
    d, a, alive, asset, flags, views = [], [], [], [], [], []

    def record(p, e):
        d.append(p.self_pos.copy())
        a.append(e.self_pos.copy())
        alive.append(e.self_alive.copy())
        asset.append(p.asset_pos.copy())

    record(pv, ev)
    while True:
        action, fb = law.plan(pv)
        flags.append(fb.copy())
        views.append(pv)
        r = core.step(action, raid.act(ev))
        pv, ev = r.pursuer_view, r.evader_view
        record(pv, ev)
        if r.terminated or r.truncated:
            break
    return Episode(game, seed, fallback, core.dt, np.array(d), np.array(a), np.array(alive),
                   np.array(asset), flags, views, bool(r.info["pursuer_win"]))


def find_seeds(game, want, count, limit=200):
    """The first `count` seeds from SEED0 for which want(old, new) is true."""
    found = []
    for seed in range(SEED0, SEED0 + limit):
        old, new = run(game, seed, "park"), run(game, seed, "adaptive")
        if want(old, new):
            found.append((old, new))
            if len(found) == count:
                break
    return found
