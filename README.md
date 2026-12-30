# dogfight

A 2v2 drone game in 3D, to compare hand-written behaviour trees with learned policies. All
results are from simulation.

<img src="writeup/figures/readme_episode.gif" width="720" alt="One assault episode from above and from the side. Two defenders stop two attackers before they reach the asset.">

*`assault`, scripted defenders against scripted attackers, seed 30000, one third speed. This is
the first seed from 30000 where the defenders stop both attackers.*

- Three games: `tag`, `assault` (protect a fixed asset) and `escort` (protect a convoy).
- Scripted intercept laws, PPO self-play, behaviour cloning and DAgger.
- A behaviour tree (the gate) that gives each agent to the law or to the policy.
- A safety filter for the geofence and the speed limit.
- A model of link delay, noise and packet loss.
- A Python research stack and a C++ runtime (BehaviorTree.CPP, ONNX Runtime).

## Results

In `assault` and `escort`, the learned policies that ship do not help. The defenders got better
when I repaired the scripted law: its fallback for the case with no intercept point.

| defender win rate | `assault` | `escort` |
|---|---|---|
| scripted law, old fallback | 0.765 | 0.491 |
| scripted law, new fallback | 0.801 | 0.591 |
| new fallback + gate with the shipped policy | 0.800 | 0.532 |
| new fallback + gate with a behaviour clone | not run | 0.781 |

Each value is the mean of 8 blocks of 200 episodes, with scripted attackers, a perfect link and
no safety filter. Single blocks differ widely: the new fallback adds 0.040 to 0.180 in `escort`.

The behaviour clone is an exception that I cannot explain. I found it after the fact among the
DAgger iterations, and the repository does not ship it.

In `tag`, the scripted law wins 0.46, the gate 0.19 and the gate with the safety filter 0.42
(one block of 200 episodes).

<img src="writeup/figures/readme_headline.svg" width="720" alt="Win rates with 95% intervals and paired differences for assault and escort.">

*(a, b) Win rates with 95% intervals. (c, d) Paired differences. A large dot is the mean and each
small dot is one block.*

## Link delay

<img src="writeup/figures/readme_latency.svg" width="720" alt="Defender win rate and paired differences against state latency from 0 to 120 ms.">

*Only the defenders see a delayed state. Same 8 blocks. A band goes from the smallest to the
largest block.*

At 60 ms of delay, the `assault` win rate falls from 0.801 to 0.271. The safety filter brings it
back to 0.454. In `escort` the filter does not give a clear gain at any delay.

## Run

You need Linux and [uv](https://docs.astral.sh/uv/). No result needs a GPU.

```bash
uv sync
uv run python scripts/reproduce.py --check   # results table, about 5 minutes
uv run python scripts/link_study.py --check  # link delay, about 30 minutes
uv run pe-games --episodes 200               # all games, about 8 minutes
uv run pe-viz --controller bt_safe --out rollout.mp4   # video of one episode, needs EGL
```

The times are for an Intel Core Ultra 9 285H, and the two checks used 2 cores. `--check` fails
if a win count differs from the committed file.

For the C++ runtime, install `gcc`, `cmake`, `ninja`, `git`, ZeroMQ and ONNX Runtime. Run
`uv sync` first, because the build links the MuJoCo library in `.venv`.

```bash
cmake -S cpp -B cpp/build -G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5
ninja -C cpp/build
./cpp/build/pe_run --controller bt_safe
```

Ubuntu has no ONNX Runtime package. See [docs/method.md](docs/method.md#c-runtime).

## Limits

- The agents are point masses with drag. They have no attitude loop, and nothing flew.
- The attackers are scripted, with one tactic. I did not train the two sides together.
- The link is a model. I did not measure a real link.
- The control period is 60 ms in `assault` and `escort` and 100 ms in `tag`. A faster loop can
  change the delay curves.
- There is no correction for multiple comparisons. The first two blocks also selected the new
  fallback and the policies.

## Tests

```bash
uv run pytest -q
cd cpp/build && ./pe_tests && cd ../.. && bash scripts/ci_parity.sh
```

The parity script makes 14 comparisons of Python with C++ from fixed starts. It shows that the
two agree, not that they are correct.

## Documents

- [Method](docs/method.md): games, fallback rules, gate, all controllers, C++ runtime.
- [Full study](writeup/when-each-wins.md), with the earlier laws and gates.
- [Known problems](docs/REVIEW.md) and [next steps](docs/ROADMAP.md).

The licence is [MIT](LICENSE).
