import numpy as np
from stable_baselines3 import PPO
from robot_env import RobotEnv

env = RobotEnv()
model = PPO.load("robot_ppo", device="cpu")

for ep in range(20):
    obs, _ = env.reset(seed=ep)
    steps, done, trunc = 0, False, False
    while not (done or trunc):
        action, _ = model.predict(obs, deterministic=True)
        obs, r, done, trunc, _ = env.step(int(action))
        steps += 1
    if done:
        sector = int(np.argmin(obs))
        angle = -180 + 15 * sector + 7.5    
        print(f"episode {ep + 1}: CRASH at step {steps}, nearest object at {angle:+.0f} deg, {obs.min() * 10:.2f} m")
    else:
        print(f"episode {ep + 1}: survived")
