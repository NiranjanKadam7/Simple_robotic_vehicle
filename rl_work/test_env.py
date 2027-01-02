from robot_env import RobotEnv

env = RobotEnv()
obs, _ = env.reset()
for i in range(300):
    obs, r, done, trunc, _ = env.step(env.action_space.sample())
    print(f"{i:3d} reward={r:6.2f} closest={obs.min() * 10:.2f} m")
    if done or trunc:
        print("--- reset ---")
        obs, _ = env.reset()
      
