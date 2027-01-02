from stable_baselines3 import PPO
from robot_env import RobotEnv

env = RobotEnv()
model = PPO.load("robot_ppo", device="cpu")

EPISODES = 30
lengths, crashes = [], 0

for ep in range(EPISODES):
    obs, _ = env.reset(seed=ep + 100)
    steps, done, trunc = 0, False, False
    while not (done or trunc):
        action, _ = model.predict(obs, deterministic=True)
        obs, r, done, trunc, _ = env.step(int(action))
        steps += 1
    lengths.append(steps)
    crashes += int(done)
    print(f"episode {ep + 1}: {steps} steps, {'CRASH' if done else 'survived'}")

print(f"\nsurvived {EPISODES - crashes}/{EPISODES}, average length {sum(lengths) / EPISODES:.0f}")
