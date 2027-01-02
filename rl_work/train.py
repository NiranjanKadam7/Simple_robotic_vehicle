from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from robot_env import RobotEnv

env = RobotEnv()

checkpoint = CheckpointCallback(save_freq=8192, save_path="./checkpoints/",
                                name_prefix="robot_ppo")

model = PPO("MlpPolicy", env, verbose=1, device="cpu", ent_coef=0.03)

try:
    model.learn(total_timesteps=100_000, callback=checkpoint)
finally:
    model.save("robot_ppo")   # saved even if you press Ctrl+C
