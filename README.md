







<img width="1920" height="1018" alt="Screenshot (47)" src="https://github.com/user-attachments/assets/9abe6dc9-c553-4ae7-aaec-0c9de3f6734e" />

https://github.com/user-attachments/assets/d13efa7b-1094-4a24-99d8-0fa0f9cd0422







## Reinforcement Learning: Obstacle Avoidance

A reinforcement learning (RL) agent was trained in simulation to drive the differential-drive robot around a Gazebo world without hitting obstacles. The agent learns only from a 2D lidar and a reward signal. No map and no hand-written avoidance rules are used.

![Trained policy driving in Gazebo]([media/obstacle_avoidance_demo.gif](https://github.com/user-attachments/assets/d13efa7b-1094-4a24-99d8-0fa0f9cd0422))

### Overview

| | |
|---|---|
| **Task** | Drive around a furnished room without colliding |
| **Algorithm** | PPO (Stable-Baselines3, `MlpPolicy`) |
| **Environment** | Custom Gymnasium environment wrapping ROS 2 + Gazebo |
| **Sensors** | 2D lidar (360 rays, 10 Hz, 10 m range) and odometry |
| **Training** | 100,000 steps (about 3.5 hours of simulation at roughly 8 steps/s, CPU) |
| **Stack** | ROS 2 Jazzy, Gazebo, `ros_gz_bridge`, Gymnasium, PyTorch |

### How it works

```
Gazebo (robot + lidar) <-> ros_gz_bridge <-> ROS 2 node (Gymnasium env) <-> PPO agent
```

Gazebo runs the robot as usual. A Python program publishes velocity commands on `/cmd_vel`, reads `/scan` and `/odom`, computes a reward, and trains the policy.

**Observation (24 values):** the 360 lidar rays are reduced to 24 sectors of 15 degrees. Each value is the closest distance in that sector, scaled to 0-1.

**Actions (3, discrete):**

| Action | Command |
|---|---|
| 0 | Drive forward at 0.5 m/s |
| 1 | Rotate left on the spot at 0.8 rad/s |
| 2 | Rotate right on the spot at 0.8 rad/s |

**Episode:** one step lasts 0.1 s. An episode ends on a collision (an object within 0.4 m of the lidar) or after 500 steps. Every episode starts with a random heading, and the robot is teleported back to the start with Gazebo's `set_pose` service.

### Reward design

The final reward, per step:

- **+ forward speed** (measured from odometry)
- **- 0.05** for turning (so it does not spin for no reason)
- **+ 0.3** for turning when something is within 1.5 m straight ahead
- **- (1.5 - d) x 1.5** for driving forward when something is closer than 1.5 m ahead
- **- (1.0 - d) x 2.0** whenever any object is closer than 1.0 m
- **- 10** on a collision (overrides everything above)

### Results

All evaluations use the deterministic policy and random start headings. The later tests are seeded, so every model sees the same starting headings.

| Version | Change | Survived (500 steps, no crash) | Avg. episode length |
|---|---|---|---|
| v1 | Crash penalty + mild proximity penalty, 100k steps | 11/20 (55%) | 381 |
| v2 | Stronger proximity penalty, 200k steps | 7/20 (35%) and 9/20 (45%) | about 395 |
| v3 | Pure-rotation turns, 100k steps | 13/30 (43%) | 385 |
| **v4** | **Reactive reward (final)**, 100k steps | **25/30 (83%)** | about 446 |
| v4 | Same model, new unseen headings (seeds 100-129) | **27/30 (90%)** | 467 |

The final model was tested on 30 headings it had never been evaluated on, and it scored 90% there, so the 83% result was not just luck with one set of headings.

### What I learned

1. **Longer training did not help; the reward did.** Doubling the training to 200k steps did not improve on v1. Probing the trained policy showed it chose "forward" about 92% of the time whatever the lidar showed, so it was ignoring its sensor.
2. **Rewarding the reaction directly fixed it.** A crash penalty alone only tells the agent that something went wrong after the fact. Adding a reward for turning when an obstacle is ahead, and a penalty for driving at it, raised survival from 43% to about 85-90%.
3. **Watch the agent, not only the reward curve.** An early run reached long episodes by spinning in circles, a reward loophole that looked like success in the logs.
4. **Evaluate on seeded, held-out episodes.** Small unseeded tests varied by 10-20 percentage points between runs.

### Limitations

- Trained and tested in simulation only (no sim-to-real transfer).
- One world and one start position (the heading is random), so it may not transfer to other layouts.
- Evaluation uses 30 episodes per test, so small differences are within noise.
- The remaining failures are mostly early crashes (about 160-185 steps) near one area of the room. They are not yet investigated.

### Run it yourself

Requirements: ROS 2 Jazzy, Gazebo, `ros_gz_bridge`, Python 3.12.

```bash
# Python environment (the flag lets it see rclpy)
python3 -m venv ~/rl_env --system-site-packages
source ~/rl_env/bin/activate
pip install gymnasium stable-baselines3 torch

# Terminal 1: start the simulation (robot, world, bridge)
ros2 launch my_robot_bringup my_robot_gazebo.launch.xml

# Terminal 2: train
cd rl_work
python3 train.py

# Evaluate the saved model (30 episodes)
python3 evaluate.py

# Watch the trained policy drive
python3 run_policy.py
```

If the simulation freezes during a long run, `python3 train_resume.py` continues from the newest checkpoint.

The bridge must carry `/cmd_vel`, `/scan`, `/odom` and `/clock`. Note that `set_pose` in `robot_env.py` uses the world name `empty` and the model name `new_robo`.

### RL files

| File | Purpose |
|---|---|
| `robot_env.py` | Gymnasium environment (observation, actions, reward, reset) |
| `train.py` | Train from scratch with PPO and save checkpoints |
| `train_resume.py` | Resume from the newest checkpoint |
| `evaluate.py` | Run 30 seeded episodes and report survival rate |
| `evaluate_diag.py` | Report where each crash happened (angle and distance) |
| `run_policy.py` | Run the trained policy live |
| `test_env.py` | Sanity-check the environment with random actions |

### Next steps

- Goal reaching: add the distance and angle to a target to the observation.
- Randomise the start position and the world layout to test generalisation.
- Apply the same approach to the 4-DOF robotic arm.
