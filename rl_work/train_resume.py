import glob
import re
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from robot_env import RobotEnv

TOTAL_STEPS = 100_000

env = RobotEnv()

files = glob.glob("checkpoints/robot_ppo_*_steps.zip")
files.sort(key=lambda f: int(re.search(r"_(\d+)_steps", f).group(1)))

model = None
for f in reversed(files):                 # newest first; skip any broken file
    try:
        model = PPO.load(f, env=env, device="cpu")
        print("Resumed from", f, "at", model.num_timesteps, "steps")
        break
    except Exception as e:
        print("Could not load", f, "->", e)

if model is None:
    raise SystemExit("No usable checkpoint found")

checkpoint = CheckpointCallback(save_freq=8192, save_path="./checkpoints/",
                                name_prefix="robot_ppo")

remaining = TOTAL_STEPS - model.num_timesteps
try:
    model.learn(total_timesteps=remaining, callback=checkpoint,
                reset_num_timesteps=False)
finally:
    model.save("robot_ppo")
    
