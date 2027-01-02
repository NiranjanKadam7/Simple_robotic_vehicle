import time
import subprocess
import numpy as np
import rclpy
from rclpy.node import Node
import gymnasium as gym
from gymnasium import spaces
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry

WORLD = "empty"
MODEL = "new_robo"


class RobotEnv(gym.Env):
    def __init__(self):
        super().__init__()
        rclpy.init()
        self.node = Node("rl_env")
        self.pub = self.node.create_publisher(Twist, "/cmd_vel", 10)
        self.node.create_subscription(LaserScan, "/scan", self._scan_cb, 10)
        self.node.create_subscription(Odometry, "/odom", self._odom_cb, 10)

        self.observation_space = spaces.Box(0.0, 1.0, shape=(24,), dtype=np.float32)
        self.action_space = spaces.Discrete(3)   

        self.max_range = 10.0
        self.scan = np.ones(24, dtype=np.float32)
        self.vel = 0.0
        self.steps = 0

    def _scan_cb(self, msg):
        r = np.nan_to_num(np.array(msg.ranges), nan=self.max_range, posinf=self.max_range)
        r = np.clip(r, 0.0, self.max_range) / self.max_range
        self.scan = np.array([c.min() for c in np.array_split(r, 24)],
                             dtype=np.float32)

    def _odom_cb(self, msg):
        self.vel = msg.twist.twist.linear.x

    def _spin(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            rclpy.spin_once(self.node, timeout_sec=0.01)

    def step(self, action):
        cmd = Twist()
        if action == 0:
            cmd.linear.x = 0.5
        elif action == 1:
            cmd.linear.x = 0.0
            cmd.angular.z = 0.8
        else:
            cmd.linear.x = 0.0
            cmd.angular.z = -0.8
        self.pub.publish(cmd)
        self._spin(0.1)

        self.steps += 1

        crashed = bool(self.scan.min() < 0.04)
        closest = float(self.scan.min()) * self.max_range         
        front = float(self.scan[10:14].min()) * self.max_range     

        reward = self.vel
        if action != 0:
            reward -= 0.05                      
            if front < 1.5:
                reward += 0.3                    
        elif front < 1.5:
            reward -= (1.5 - front) * 1.5        
        if closest < 1.0:
            reward -= (1.0 - closest) * 2.0
        if crashed:
            reward = -10.0
        truncated = self.steps >= 500
        return self.scan.copy(), reward, crashed, truncated, {}

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.pub.publish(Twist())                       
        yaw = float(self.np_random.uniform(-np.pi, np.pi)) 
        req = (f'name: "{MODEL}", '
               f'position: {{x: 0, y: 0, z: 0.15}}, '
               f'orientation: {{z: {np.sin(yaw / 2):.4f}, w: {np.cos(yaw / 2):.4f}}}')
        subprocess.run(
            ["gz", "service", "-s", f"/world/{WORLD}/set_pose",
             "--reqtype", "gz.msgs.Pose", "--reptype", "gz.msgs.Boolean",
             "--timeout", "2000", "--req", req],
            capture_output=True)
        self.steps = 0
        self._spin(0.5)                                 # wait for fresh sensor data
        return self.scan.copy(), {}
