# pursuit-evasion

A 2v2 pursuit-evasion testbed in 3D (MuJoCo). It asks when a hand-written behaviour tree is
sufficient, and when a learned policy behind a gate in that tree adds something. It has a Python
research stack and a C++ runtime (BehaviorTree.CPP, ONNX Runtime) that must agree exactly.

In the two air-defence games, `assault` and `escort`, two interceptor drones stop two faster
missiles. An early gate, which gave one regime of the scripted law to a learned policy, raised the
win rate. Two repairs to the scripted law removed the need for that gate
([writeup](writeup/when-each-wins.md), section 7).

<img src="writeup/figures/readme_episode.gif" width="720" alt="3D animation of one escort episode: two defenders stop two attackers before they reach the convoy.">

*One simulated `escort` episode: scripted defenders (new fallback rule) against scripted attackers,
seed 30000, half speed. No learned policy. Seed rule: the first seed from 30000 that the defenders
win with both attackers stopped. The altitude axis is stretched.*

## Result

The defender law flies a lead intercept. When no intercept exists, it uses a fallback rule. The old
rule holds a gate point near the present position of the asset. The new rule pursues the attacker if
the asset is static, and guards the predicted position of the asset if it moves.

| defender stack | `assault` | `escort` |
|---|---|---|
| old fallback rule | 0.750 | 0.420 |
| new fallback rule | 0.790 | 0.600 |
| new rule + shipped policy in the fallback regime | 0.775 | 0.495 |
| new rule + behaviour clone in the fallback regime | not run | 0.785 |

| paired difference [95% interval] | `assault` | `escort` |
|---|---|---|
| new rule - old rule | +0.040 [+0.015, +0.070] | +0.180 [+0.115, +0.245] |
| shipped policy gate - new rule | -0.015 [-0.040, +0.005] | -0.105 [-0.175, -0.035] |
| behaviour clone gate - new rule | not run | +0.185 [+0.115, +0.260] |

Conditions: n = 200 episodes per cell, seeds 30000 to 30199, the same starts for each row, scripted
attackers, no link delay or noise. The intervals are paired bootstrap intervals, without a
correction for multiple comparisons.

<img src="writeup/figures/readme_headline.svg" width="720" alt="Win rates with 95% intervals and paired differences for assault and escort.">

*(a, b) Win rates with 95% Wilson intervals. (c, d) Paired differences. The dashed line is no
difference.*

- **The gate with the shipped policy adds nothing measurable over the new rule.** In `assault` the
  interval includes no difference. In `escort` the gate is worse. The shipped defender trees thus
  give no regime to a policy.
- **One exception.** A behaviour clone of the scripted law (DAgger iteration 0, `escort`) adds
  +0.185 over the new rule. It was found after the fact among the training iterations, and this seed
  block did not take part in that choice. The repo does not ship it, and no scripted rule here
  explains it.
- The scope is these two games, these policies, this scripted opponent and a perfect link.

## What the fallback rule changes

<img src="writeup/figures/readme_rules.svg" width="720" alt="Top view of one state in each game, with the aim point of the old rule and of the new rule.">

*Diagram of the two rules on real states, top view. For each game: the first state from seed 30000
where a defender has no intercept and its attacker is more than 12 m from the asset. (a) Both rules
hold a gate point, the new one relative to the predicted asset. (b) The new rule pursues.*

<img src="writeup/figures/readme_old_new.gif" width="720" alt="Animation of the old and the new rule from the same start: the old rule lets an attacker through, the new rule does not.">

*The same `escort` start with each rule, top view, half speed. Seed rule: the first seed from 30000
that the new rule wins and the old rule loses. One episode is an example, not evidence.*

<img src="writeup/figures/readme_paths.svg" width="720" alt="Paths for four escort seeds with the old rule in the top row and the new rule in the bottom row.">

*`escort` paths, top view, altitude not shown. Columns (a) to (c): the first three seeds that only
the new rule wins. Column (d): the first seed that only the old rule wins. Circles and squares are
starts. A diamond is the last position of the convoy.*

## The gate

<img src="writeup/figures/readme_gate_trees.svg" width="720" alt="Diagrams of the pursuer gate tree for tag and the defender gate tree for assault and escort.">

*Diagrams of two of the trees that the C++ runtime loads (`cpp/trees/`), made from the XML. The
gate picks one source for each agent at each control step. A grey box gives the step to the policy.*

## All games

| game (win) | scripted | policy alone | gated | gated + safety filter |
|---|---|---|---|---|
| `tag` (both tagged) | 0.46 | 0.20 | 0.19 | 0.42 |
| `assault` (asset held) | 0.78 | 0.04 | 0.78 | 0.83 |
| `escort` (convoy held) | 0.63 | 0.25 | 0.63 | 0.59 |

Conditions: n = 200 episodes, seeds 10000 to 10199, shipped models, perfect link. These are point
estimates without intervals. In `tag` the gate still gives three regimes to the policy, and it
loses to the scripted law. In the defence games the gated stack equals the scripted law, because
those gates give nothing to a policy. The command is
`uv run pe-games --episodes 200` (approximately 8 minutes). It writes to `results/`. The data of
this table is in [`writeup/data/games.json`](writeup/data/games.json).

## Run it

You need [uv](https://docs.astral.sh/uv/) and Linux. uv installs Python 3.12 and a CPU build of
PyTorch.

```bash
uv sync
uv run pytest -q
uv run python scripts/reproduce.py --check   # the two tables in "Result", approximately 1 minute
```

The times are for an Intel Core Ultra 9 285H. `--check` compares each win count with
[`scripts/reproduce_expected.json`](scripts/reproduce_expected.json) and fails on a difference.

More commands:

```bash
uv run pe-viz --controller bt_safe --out rollout.mp4        # one tag episode, gate + filter (needs EGL)
uv run pe-ablate --game assault --side pursuers             # the value of each gate branch
uv run pe-explore --game assault --seed 3                   # step-by-step HTML viewer in results/
```

Training writes to `runs/`, so it does not replace the shipped models in `models/`. A new self-play
policy from this budget does not win. The shipped tag policy `pursuer_dagger` comes from DAgger.

```bash
uv run pe-train --generations 5 --steps-per-gen 30000 --n-envs 8 --out runs/selfplay
uv run python -m pursuit_evasion.train.imitation --expert bt \
    --model runs/selfplay/pursuer.zip --finetune-steps 60000 --out runs/selfplay
```

The figure scripts are in [`scripts/figures/`](scripts/figures): `headline.py`, `rules.py`,
`paths.py`, `animate.py` and `diagrams.py`. Run each one with `uv run python`.

## C++ runtime

<img src="writeup/figures/readme_runtimes.svg" width="720" alt="Diagram of the Python and C++ control loops and the parity check that compares their outputs.">

*Diagram of the two runtimes. The parity check compares the results of the whole loop from fixed
starts. It shows that the two agree. It cannot show that they are correct.*

System packages:

| | Arch | Ubuntu |
|---|---|---|
| build tools | `gcc cmake ninja git` | `g++ cmake ninja-build git` |
| ZeroMQ (Groot2 live view) | `zeromq` | `libzmq3-dev` |
| ONNX Runtime | `onnxruntime-cpu` | no package: use the release archive below |

Run `uv sync` first, because the build links the MuJoCo library in `.venv`. The first configure
downloads BehaviorTree.CPP and doctest.

```bash
cd cpp
cmake -S . -B build -G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5
ninja -C build
./build/pe_tests
./build/pe_run --controller bt_safe                        # tag: gate + DAgger policy + filter
./build/pe_run --controller scripted                       # tag: the scripted baseline
./build/pe_run --game assault --controller bt_safe         # assault: scripted law + filter
cd ..
bash scripts/ci_parity.sh                                  # 14 Python against C++ checks
```

On these 100 C++ starts, the gated tag stack wins 0.33 and the scripted law wins 0.65. The C++
starts are not the Python starts, so do not compare these values with the table above.

For Ubuntu, get the ONNX Runtime release before the configure step. Then add the two paths to the
`cmake` command. CI uses this method.

```bash
curl -sSfLO https://github.com/microsoft/onnxruntime/releases/download/v1.29.0/onnxruntime-linux-x64-1.29.0.tgz
tar xzf onnxruntime-linux-x64-1.29.0.tgz
export ORT_ROOT=$PWD/onnxruntime-linux-x64-1.29.0 LD_LIBRARY_PATH=$PWD/onnxruntime-linux-x64-1.29.0/lib
cmake -S cpp -B cpp/build -G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
    -DORT_INCLUDE="$ORT_ROOT/include" -DORT_LIB="$ORT_ROOT/lib/libonnxruntime.so"
```

## Limits

- The agents are point masses with drag. There is no attitude loop, and nothing has flown.
- The opponent is scripted, with one attack doctrine. No result is from co-training.
- The result tables use a perfect link. The writeup has a link study. Its figures and most of its
  tables use the old fallback rule.
- The table in section 6 of the writeup also comes from the old fallback rule.

## Documents

- [`writeup/when-each-wins.md`](writeup/when-each-wins.md): the full study and its history.
- [`CLAUDE.md`](CLAUDE.md): architecture and invariants.
- [`docs/REVIEW.md`](docs/REVIEW.md): known issues. [`docs/ROADMAP.md`](docs/ROADMAP.md): next steps.
- [`.claude/skills/pursuit-evasion/SKILL.md`](.claude/skills/pursuit-evasion/SKILL.md): runbook.
