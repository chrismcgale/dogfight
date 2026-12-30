# Method

## Games

| game | defenders | attackers | the defenders win if |
|---|---|---|---|
| `tag` | 2 drones, 5.25 m/s | 2 drones, 4.75 m/s, they flee | they tag the two attackers |
| `assault` | 2 interceptors, 7.5 m/s | 2 missiles, 11 m/s | no missile reaches the fixed asset |
| `escort` | 2 interceptors, 7.5 m/s | 2 missiles, 11 m/s, longer burn | the convoy reaches its goal |

In `assault` and `escort` the attackers are faster, so a defender must fly to a crossing point. It
stops a missile within 1.4 m.

## Controllers

| part | function |
|---|---|
| scripted law | Gives one target to each agent and flies a lead intercept. |
| fallback | Applies if the defender law finds no intercept. |
| policy | A small network from self-play, behaviour cloning or DAgger. |
| gate | A behaviour tree that selects the law or the policy for each agent at each step. |
| safety filter | Changes a command that breaks the geofence or the speed limit. |

## Fallback rules

The old rule holds a gate point near the present position of the asset. The new rule pursues the
missile if the asset does not move. If the asset moves, it guards the predicted position.

<img src="../writeup/figures/readme_rules.svg" width="720" alt="Top view of one state in each game, with the aim point of the old rule and of the new rule.">

*Diagram on real states, top view. For each game: the first state from seed 30000 where a defender
has no intercept and its attacker is more than 12 m from the asset.*

<img src="../writeup/figures/readme_old_new.gif" width="720" alt="The old and the new rule from the same start. The old rule lets an attacker through.">

*One `escort` start, one third speed: the first seed from 30000 that the new rule wins and the old
rule loses. One episode is an example, not evidence.*

<img src="../writeup/figures/readme_paths.svg" width="720" alt="Paths for four escort seeds with the old rule and with the new rule.">

*`escort` paths, top view. Columns (a) to (c): the first three seeds that only the new rule wins.
Column (d): the first seed that only the old rule wins.*

## Paired differences

| mean [smallest, largest block] | `assault` | `escort` |
|---|---|---|
| new fallback - old fallback | +0.036 [+0.010, +0.070] | +0.100 [+0.040, +0.180] |
| gate with shipped policy - new fallback | -0.001 [-0.025, +0.020] | -0.058 [-0.105, 0.000] |
| gate with behaviour clone - new fallback | not run | +0.190 [+0.150, +0.255] |

The blocks start at seeds 10000, 110000 and 30000 to 80000 in steps of 10000. Each row has the same
starts. Intervals of at least 95% are in
[`reproduce_expected.json`](../scripts/reproduce_expected.json). The behaviour clone is DAgger
iteration 0.

## All controllers

| game | scripted | policy alone | gated | gated + safety filter |
|---|---|---|---|---|
| `tag` | 0.46 | 0.20 | 0.19 | 0.42 |
| `assault` | 0.78 | 0.04 | 0.78 | 0.83 |
| `escort` | 0.63 | 0.25 | 0.63 | 0.59 |

One block of 200 episodes (seeds 10000 to 10199), shipped models, perfect link, no intervals. The
data is in [`games.json`](../writeup/data/games.json).

## Gate

<img src="../writeup/figures/readme_gate_tag.svg" width="720" alt="The pursuer gate tree for tag, with the share of agent-steps of each branch.">

*The `tag` tree, drawn from the XML that the C++ runtime loads. A grey box gives the step to the
policy. Shares are from 200 episodes without the safety filter.*

The trees for `assault` and `escort` have the same form, but each branch gives the step to the
scripted law.

## Link delay

In `assault` the gain of the new fallback is +0.036 at 0 ms, +0.024 at 20 ms and 0.011 or less from
30 ms. In `escort` it falls from +0.100 at 0 ms to +0.036 at 120 ms. In `escort` without delay, the
safety filter loses 0.049.

The data is in [`link_study.json`](../writeup/data/link_study.json). It also has four presets of a
full radio and camera chain ([study](../writeup/when-each-wins.md), section 8.10). The uplink delay
of the presets has no effect, because the model rounds it to zero control periods.

## C++ runtime

<img src="../writeup/figures/readme_runtimes.svg" width="720" alt="The Python and C++ control loops and the parity check.">

The first configure downloads BehaviorTree.CPP and doctest. On Ubuntu, install
`g++ cmake ninja-build git libzmq3-dev`. Then get the ONNX Runtime release before the configure
step, as CI does:

```bash
curl -sSfLO https://github.com/microsoft/onnxruntime/releases/download/v1.29.0/onnxruntime-linux-x64-1.29.0.tgz
tar xzf onnxruntime-linux-x64-1.29.0.tgz
export ORT_ROOT=$PWD/onnxruntime-linux-x64-1.29.0 LD_LIBRARY_PATH=$PWD/onnxruntime-linux-x64-1.29.0/lib
cmake -S cpp -B cpp/build -G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
    -DORT_INCLUDE="$ORT_ROOT/include" -DORT_LIB="$ORT_ROOT/lib/libonnxruntime.so"
```

On 100 C++ starts, the gated `tag` stack wins 0.33 and the scripted law wins 0.65. These are not the
Python starts, so do not compare them with the tables above.

## Training and other tools

Training writes to `runs/` and does not replace the models in `models/`. A new self-play policy with
this budget does not win. The shipped `tag` policy comes from DAgger.

```bash
uv run pe-train --generations 5 --steps-per-gen 30000 --n-envs 8 --out runs/selfplay
uv run python -m pursuit_evasion.train.imitation --expert bt \
    --model runs/selfplay/pursuer.zip --finetune-steps 60000 --out runs/selfplay
uv run pe-ablate --game assault --side pursuers   # value of each gate branch
uv run pe-explore --game assault --seed 3         # step-by-step HTML viewer
```

To make a figure again, run its script in [`scripts/figures/`](../scripts/figures).
