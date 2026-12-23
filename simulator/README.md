# Right-Hook Collision Simulator

## Scenario
A car and cyclist are **both travelling in the same direction**, both with a **green light**.  
The car approaches an intersection and must **turn right** — across the bike lane.  
The cyclist is riding fast and about to cross the **pedestrian crossing**.

**The car must decide: brake or proceed?**

---

## Files
```
sim.py           — Main simulation + Gymnasium environment
train_agent.py   — Train a PPO agent with stable-baselines3
requirements.txt — Dependencies
```

---

## Quick Start

### Install
```bash
pip install -r requirements.txt
```

### Run visually (manual control)
```bash
python sim.py --demo
```
**Controls:**
| Key | Action |
|-----|--------|
| `SPACE` | Car brakes |
| `ENTER` | Car proceeds (no brake) |
| `R` | Reset episode |
| `Q` | Quit |

### Adjust speeds
```bash
python sim.py --demo --car-speed 55 --bike-speed 30
```

### Run headless (rule-based agent, 500 episodes)
```bash
python sim.py --headless
```

---

## Train an AI Agent (RL)

### Train PPO agent
```bash
python train_agent.py --steps 300000
```

### Evaluate trained model visually
```bash
python train_agent.py --eval
```

---

## Environment API (for custom models)

```python
from sim import RightHookEnv

env = RightHookEnv(randomise=True)
obs, _ = env.reset()

for _ in range(500):
    action = env.action_space.sample()  # 0=proceed, 1=brake
    obs, reward, terminated, truncated, info = env.step(action)
    if terminated or truncated:
        break

print(info['result'])  # 'collision' | 'safe_stop' | 'near_miss' | 'timeout'
```

### Observation Space (8 floats, all 0–1)
| Index | Meaning |
|-------|---------|
| 0 | Car X position (normalised) |
| 1 | Car speed (normalised) |
| 2 | Bike X position (normalised) |
| 3 | Bike speed (normalised) |
| 4 | Lateral gap between car and bike lane |
| 5 | Car time-to-crosswalk (normalised) |
| 6 | Bike time-to-crosswalk (normalised) |
| 7 | Car turn indicator on (0/1) |

### Action Space
| Action | Meaning |
|--------|---------|
| `0` | Proceed (no brake) |
| `1` | Brake now |

### Rewards
| Event | Reward |
|-------|--------|
| Collision | −100 |
| Safe stop (braked, bike passed) | +100 |
| Near miss (no contact) | +20 |
| Per frame (time pressure) | −0.1 |
| Correctly not braking (bike far) | +0.5 |

---

## Physics Model
- Speeds converted from km/h to pixels/second (scale: 10px = 1m)
- Car deceleration: ~6 m/s²  (realistic road braking)
- Bike deceleration: ~4 m/s²
- Collision detection: axis-aligned bounding boxes
- Right turn: 90° arc at intersection, ~1.2°/frame

## Extending
- Add pedestrians crossing
- Add varying reaction times / distracted driver probability
- Add multiple cars / bikes
- Swap PPO for DQN, SAC, or your own model
- Export episode data as CSV for analysis
