from stable_baselines3 import PPO
from robot_env import RobotEnv

env = RobotEnv()
model = PPO.load("robot_ppo", device="cpu")
obs, _ = env.reset()
while True:
    action, _ = model.predict(obs, deterministic=True)
    obs, r, done, trunc, _ = env.step(int(action))
    if done or trunc:
        obs, _ = env.reset()
      
