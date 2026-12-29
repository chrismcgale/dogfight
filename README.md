# dogfight

**When is a hand-written behaviour tree sufficient, and when does a learned policy add something?**
This project tests that question in a 2v2 game in 3D with point-mass agents (MuJoCo). It has a
Python research stack and a C++ runtime that must agree exactly. All results are from simulation.

<img src="writeup/figures/readme_episode.gif" width="720" alt="Animation of one assault episode from above and from the side: two defenders stop two attackers before they reach the asset.">

*One simulated `assault` episode with the scripted defenders (new fallback rule) against scripted
attackers, seed 30000, one third speed. No learned policy. Seed rule: the first seed from 30000 that
the defenders win with both attackers stopped. It is an example, not a result.*

**Short answer for these games:** a policy behind a gate helped while the scripted law had a fault.
After two repairs of the law, the shipped defender gate adds nothing in `assault`, and it loses in `escort`.
The repair of the fallback rule helps `escort` (+0.100) more than `assault` (+0.036). With link delay, the
gain in `assault` is about 0.02 at 20 ms and 0.01 or less from 40 ms. These are means over 8 blocks of seeds,
and single blocks differ widely.

## The games

| game | your side | attackers | the defender side wins when |
|---|---|---|---|
| `tag` | 2 drones, 5.25 m/s | 2 drones, 4.75 m/s, they flee | it tags both of them |
| `assault` | 2 interceptors, 7.5 m/s | 2 missiles, 11 m/s | no missile reaches the fixed asset |
| `escort` | 2 interceptors, 7.5 m/s | 2 missiles, 11 m/s, longer burn | the convoy reaches its goal |

The attackers in the defence games are faster than the defenders, so a tail chase cannot work. The
defender must fly to a crossing point. A defender stops a missile when it comes within 1.4 m.

## The method

| part | what it does |
|---|---|
| scripted law | Assigns one target to each agent and flies a lead intercept. |
| fallback rule | Used when the defender law finds no intercept. Old: hold a gate point near the present asset. New: pursue if the asset is static, or guard its predicted position if it moves. |
| policy | A small network, trained by self-play, behaviour cloning or DAgger. |
| gate | A behaviour tree that selects the law or the policy for each agent at each step. |
| safety filter | Changes a command that breaks the geofence or the speed limit. |

## Results

### The fallback rule against the gate

Each value is the mean of 8 blocks of 200 episodes, with the smallest and the largest block in brackets.

| defender stack | `assault` | `escort` |
|---|---|---|
| old fallback rule | 0.765 [0.695, 0.830] | 0.491 [0.420, 0.545] |
| new fallback rule | 0.801 [0.750, 0.850] | 0.591 [0.545, 0.630] |
| new rule + shipped policy in the fallback regime | 0.800 [0.760, 0.860] | 0.532 [0.475, 0.580] |
| new rule + behaviour clone in the fallback regime | not run | 0.781 [0.730, 0.820] |

| paired difference, mean [blocks] | `assault` | `escort` |
|---|---|---|
| new rule - old rule | +0.036 [+0.010, +0.070] | +0.100 [+0.040, +0.180] |
| shipped policy gate - new rule | -0.001 [-0.025, +0.020] | -0.058 [-0.105, 0.000] |
| behaviour clone gate - new rule | not run | +0.190 [+0.150, +0.255] |

Conditions: 1600 episodes for each cell, in the blocks that start at the seeds 10000, 110000 and 30000 to
80000 in steps of 10000. Each row has the same starts, with scripted attackers and no link delay or noise. An
exact interval of at least 95% for each mean difference is in
[`scripts/reproduce_expected.json`](scripts/reproduce_expected.json). There is no correction for multiple
comparisons. The first two blocks also selected the new rule and the policies.

<img src="writeup/figures/readme_headline.svg" width="720" alt="Win rates with 95% intervals and paired differences for assault and escort.">

*(a, b) Win rates. (c, d) Paired differences. A large dot is the mean, and each small dot is one block of 200
episodes. The dashed line is no difference.*

- **The gate with the shipped policy adds nothing over the new rule.** In `assault` the mean difference is
  -0.001. In `escort` the gate is worse, by 0.058 in the mean and by nothing in two of the 8 blocks. The
  shipped defender trees thus give no regime to a policy.
- **One exception.** A behaviour clone of the scripted law (DAgger iteration 0, `escort`) adds +0.190 over
  the new rule, and at least +0.150 in each block. It was found after the fact among the training
  iterations. The repo does not ship it, and no scripted rule here explains it.
- The scope is these two games, these policies, this scripted opponent and a perfect link.

<img src="writeup/figures/readme_rules.svg" width="720" alt="Top view of one state in each game, with the aim point of the old rule and of the new rule.">

*Diagram of the two rules on real states, top view. For each game: the first state from seed 30000
where a defender has no intercept and its attacker is more than 12 m from the asset. (a) Both rules
hold a gate point, the new one relative to the predicted asset. (b) The new rule pursues.*

<img src="writeup/figures/readme_old_new.gif" width="720" alt="Animation of the old and the new rule from the same start: the old rule lets an attacker through, the new rule does not.">

*The same `escort` start with each rule, top view, one third speed. Seed rule: the first seed from 30000
that the new rule wins and the old rule loses. One episode is an example, not evidence.*

<img src="writeup/figures/readme_paths.svg" width="720" alt="Paths for four escort seeds with the old rule in the top row and the new rule in the bottom row.">

*`escort` paths from the block that starts at seed 30000, top view, altitude not shown. Columns (a) to (c): the first three seeds that only
the new rule wins. Column (d): the first seed that only the old rule wins. Circles and squares are
starts. A diamond is the last position of the convoy.*

### All games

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

## Link delay

<img src="writeup/figures/readme_latency.svg" width="720" alt="Defender win rate and paired differences against state latency from 0 to 120 ms, for assault and escort.">

*Simulation. The defenders see a delayed state, and the attackers do not. Each point is the mean of the same
8 blocks of 200 episodes, with the same starts and link noise for each arm. A band goes from the smallest to
the largest block.*

- State latency costs both games much of the win rate. In `assault` the new rule wins 0.801 at 0 ms and 0.271
  at 60 ms.
- **In `assault`, link delay removes the gain of the new rule:** +0.036 at 0 ms, +0.034 at 10 ms, +0.024 at
  20 ms and 0.011 or less from 30 ms. In `escort` the mean gain falls from +0.100 at 0 ms to +0.036 at
  120 ms. At 40 and 60 ms, one block or more shows no gain.
- **The safety filter helps only in `assault`:** +0.183 (blocks +0.160 to +0.220) at 60 ms. In `escort` it
  loses without delay, -0.049 (blocks -0.085 to -0.030), and no latency shows a clear gain.

The data is in [`writeup/data/link_study.json`](writeup/data/link_study.json). The same file has four
presets of a whole radio and camera chain ([writeup](writeup/when-each-wins.md), section 8.10). The uplink
delay of each preset (6 or 20 ms) has no effect: the model applies it in whole control periods, so it rounds
to zero.

## The gate

<img src="writeup/figures/readme_gate_tag.svg" width="720" alt="Diagram of the pursuer gate tree for tag, with the share of agent-steps that each branch gets.">

*Diagram of the tree that flies `tag`, made from the XML that the C++ runtime loads
(`cpp/trees/`). A grey box gives the step to the policy. Shares: 200 episodes, seeds 10000 to 10199,
gate without the safety filter.*

The two trees for the defence games have the same form, but each branch gives the step to the
scripted law. The reason is measured: no policy improved on the law there, except the clone above.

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
- The tables above use a perfect link. The link study is a model of a link, not a measurement of one.
- `assault` and `escort` have a control period of 60 ms (a time step of 20 ms, repeated three times). `tag`
  has 100 ms. A state latency shorter than the period is a linear interpolation between two states. A faster
  control loop, for example 100 Hz, can give a different curve.
- The table of all games has no intervals.
- Sections 7 to 8.9 of the writeup are history. Their numbers come from earlier laws and gates.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Linux. uv installs Python 3.12 and a CPU build of
PyTorch. No result needs a GPU.

```bash
uv sync
uv run pytest -q
uv run python scripts/reproduce.py --check   # the headline tables
uv run python scripts/link_study.py --check  # the link study, long
```

Each `--check` compares the win counts with a committed file and fails on a difference. To make a
figure again, run its script in [`scripts/figures/`](scripts/figures) with `uv run python`.

| result | command | what you need | time |
|---|---|---|---|
| headline tables | `scripts/reproduce.py --check` | uv, 2 processor cores | about 5 minutes |
| link study | `scripts/link_study.py --check` | uv, 2 processor cores | about 30 minutes |
| table of all games | `uv run pe-games --episodes 200` | uv | about 8 minutes |
| gate shares | `scripts/gate_shares.py` | uv | about 1 minute |
| figures and animations | `scripts/figures/*.py` | uv and the committed data files | seconds each |
| C++ parity | `bash scripts/ci_parity.sh` | the C++ build below | about 1 minute |
| video of an episode | `uv run pe-viz` | a display driver with EGL | seconds |

The times are for an Intel Core Ultra 9 285H. Run the scripts with `uv run python`.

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

## Documents

- [`writeup/when-each-wins.md`](writeup/when-each-wins.md): the full study and its history.
- [`CLAUDE.md`](CLAUDE.md): architecture and invariants.
- [`docs/REVIEW.md`](docs/REVIEW.md): known issues. [`docs/ROADMAP.md`](docs/ROADMAP.md): next steps.
- [`.claude/skills/pursuit-evasion/SKILL.md`](.claude/skills/pursuit-evasion/SKILL.md): runbook.

The licence is [MIT](LICENSE).
