"""
train_agent.py — Train a PPO agent on the Right-Hook Collision Environment
===========================================================================

Usage:
    pip install stable-baselines3
    python train_agent.py               # train for 200k steps
    python train_agent.py --eval        # evaluate saved model visually
    python train_agent.py --steps 500000

The agent learns:
    - When to brake (action=1) vs proceed (action=0)
    - Based on 8 observations: car/bike positions, speeds, TTC, etc.
"""

import argparse
import os
import numpy as np

try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError:
    raise ImportError("pip install gymnasium")

# Register our env as a proper Gym environment
from sim import RightHookEnv, W, TURN_START_X, RightHookEnv

class RightHookGymEnv(RightHookEnv, gym.Env):
    """Wraps RightHookEnv as a proper gymnasium.Env"""
    def __init__(self, render_mode=None, randomise=True):
        gym.Env.__init__(self)
        RightHookEnv.__init__(self, render_mode=render_mode, randomise=randomise)

    def reset(self, seed=None, options=None):
        if seed is not None:
            np.random.seed(seed)
        return RightHookEnv.reset(self)

    def step(self, action):
        return RightHookEnv.step(self, action)

    def render(self):
        return RightHookEnv.render(self)

    def close(self):
        return RightHookEnv.close(self)


def train(total_steps=200_000, save_path="models/righthook_ppo"):
    try:
        from stable_baselines3 import PPO
        from stable_baselines3.common.env_util import make_vec_env
        from stable_baselines3.common.callbacks import EvalCallback
    except ImportError:
        print("stable-baselines3 not found.")
        print("    Install: pip install stable-baselines3")
        return

    os.makedirs("models", exist_ok=True)
    os.makedirs("logs",   exist_ok=True)

    print(f"\nTraining PPO agent for {total_steps:,} steps…")
    print("    Observation: 8 floats (car/bike pos, speed, TTC, etc.)")
    print("    Actions: 0=proceed, 1=brake\n")

    # Vectorised training envs
    env = make_vec_env(lambda: RightHookGymEnv(randomise=True), n_envs=4)

    # Separate eval env
    eval_env = RightHookGymEnv(randomise=False)

    eval_cb = EvalCallback(
        eval_env,
        best_model_save_path=save_path,
        log_path="logs/",
        eval_freq=5000,
        n_eval_episodes=50,
        deterministic=True,
        verbose=1,
    )

    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=3e-4,
        n_steps=1024,
        batch_size=64,
        n_epochs=10,
        gamma=0.99,
        gae_lambda=0.95,
        clip_range=0.2,
        verbose=1,
        tensorboard_log="logs/",
        policy_kwargs=dict(net_arch=[64, 64]),
    )

    model.learn(total_timesteps=total_steps, callback=eval_cb, progress_bar=True)
    model.save(f"{save_path}/final")
    print(f"\nTraining complete. Model saved to {save_path}/final.zip")
    env.close()


def evaluate(model_path="models/righthook_ppo/best_model", n_episodes=10):
    try:
        from stable_baselines3 import PPO
    except ImportError:
        print("stable-baselines3 not found. pip install stable-baselines3")
        return

    if not os.path.exists(model_path + ".zip"):
        print(f"No model found at {model_path}.zip")
        print("    Run: python train_agent.py first")
        return

    print(f"\nEvaluating model: {model_path}")
    model = PPO.load(model_path)
    env = RightHookGymEnv(render_mode="human", randomise=True)

    results = {}
    for ep in range(n_episodes):
        obs, _ = env.reset()
        done = False
        total_reward = 0
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(int(action))
            env.render()
            total_reward += reward
            done = terminated or truncated

        r = info.get('result', 'timeout')
        results[r] = results.get(r, 0) + 1
        print(f"  Ep {ep+1:2d}: {r:12s}  reward={total_reward:.1f}")

    env.close()
    print("\n── Evaluation Summary ──────────────────")
    for k, v in results.items():
        print(f"  {k:12s}: {v}/{n_episodes}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval",  action="store_true", help="Evaluate saved model")
    parser.add_argument("--steps", type=int, default=200_000, help="Training steps")
    parser.add_argument("--model", type=str, default="models/righthook_ppo/best_model")
    args = parser.parse_args()

    if args.eval:
        evaluate(args.model)
    else:
        train(args.steps)
