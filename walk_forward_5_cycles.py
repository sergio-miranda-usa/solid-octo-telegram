#!/usr/bin/env python3
# coding=utf8
"""
Walk forward for 5 gait cycles on Hi Wonder PuppyPi (Raspberry Pi quadruped).

Based on Hi Wonder PuppyPi motion control documentation:
https://docs.hiwonder.com/projects/PuppyPi/en/latest/docs/20.ROS2_Motion_Control_Course.html

Prerequisites (on the PuppyPi robot):
  1. Power on the robot and wait for the startup beep.
  2. Run from the robot's Python environment where puppypi_control is installed.

Usage:
  python3 walk_forward_5_cycles.py
"""

import math
import sys
import time

import numpy as np

sys.path.append("/home/ubuntu/software/puppypi_control/")
from servo_controller import setServoPulse
from puppy_kinematics import HiwonderPuppy, PWMServoParams

# Forward speed in cm/s (positive x = forward). Range: -20 to 20 per Hi Wonder docs.
PUPPY_MOVE = {"x": 5.0, "y": 0.0, "yaw_rate": 0.0}

# Number of complete gait cycles before stopping.
CYCLES = 5

# Gait selection: 'Trot', 'Amble', or 'Walk'
GAIT = "Trot"

PUPPY_POSE = {
    "roll": math.radians(0),
    "pitch": math.radians(0),
    "yaw": 0.0,
    "height": -10.0,
    "x_shift": 0.5,
    "stance_x": 0.0,
    "stance_y": 0.0,
}

if GAIT == "Trot":
    GAIT_CONFIG = {
        "overlap_time": 0.2,
        "swing_time": 0.3,
        "clearance_time": 0.0,
        "z_clearance": 5.0,
    }
    PUPPY_POSE["x_shift"] = -0.6
elif GAIT == "Amble":
    GAIT_CONFIG = {
        "overlap_time": 0.1,
        "swing_time": 0.2,
        "clearance_time": 0.1,
        "z_clearance": 5.0,
    }
    PUPPY_POSE["x_shift"] = -0.9
elif GAIT == "Walk":
    GAIT_CONFIG = {
        "overlap_time": 0.1,
        "swing_time": 0.2,
        "clearance_time": 0.3,
        "z_clearance": 5.0,
    }
    PUPPY_POSE["x_shift"] = -0.65
else:
    raise ValueError(f"Unsupported gait: {GAIT!r}. Use 'Trot', 'Amble', or 'Walk'.")


def stance(x=0.0, y=0.0, z=-11.0, x_shift=2.0):
    """Build foot stance array. Units: cm."""
    return np.array(
        [
            [x + x_shift, x + x_shift, -x + x_shift, -x + x_shift],
            [y, y, y, y],
            [z, z, z, z],
        ]
    )


def gait_cycle_duration(gait_name, gait_config):
    """
    Estimate one complete gait cycle duration (seconds).

    Trot: one cycle = phases (a,b,c,d) = 2 * (swing_time + overlap_time)
    Walk/Amble: one cycle = all four legs step once = 4 * (swing_time + overlap_time)
    """
    overlap = gait_config["overlap_time"]
    swing = gait_config["swing_time"]

    if gait_name == "Trot":
        return 2.0 * (swing + overlap)
    return 4.0 * (swing + overlap)


def main():
    puppy = HiwonderPuppy(
        setServoPulse=setServoPulse,
        servoParams=PWMServoParams(),
        dof="8",
    )

    puppy.stance_config(
        stance(
            PUPPY_POSE["stance_x"],
            PUPPY_POSE["stance_y"],
            PUPPY_POSE["height"],
            PUPPY_POSE["x_shift"],
        ),
        PUPPY_POSE["pitch"],
        PUPPY_POSE["roll"],
    )
    puppy.gait_config(
        overlap_time=GAIT_CONFIG["overlap_time"],
        swing_time=GAIT_CONFIG["swing_time"],
        clearance_time=GAIT_CONFIG["clearance_time"],
        z_clearance=GAIT_CONFIG["z_clearance"],
    )

    puppy.start()
    puppy.move_stop(servo_run_time=500)
    time.sleep(0.5)

    cycle_time = gait_cycle_duration(GAIT, GAIT_CONFIG)
    walk_duration = CYCLES * cycle_time

    print(f"Gait: {GAIT}")
    print(f"Forward speed: {PUPPY_MOVE['x']} cm/s")
    print(f"Cycle duration: {cycle_time:.2f}s")
    print(f"Walking for {CYCLES} cycles ({walk_duration:.2f}s)...")

    puppy.move(
        x=PUPPY_MOVE["x"],
        y=PUPPY_MOVE["y"],
        yaw_rate=PUPPY_MOVE["yaw_rate"],
    )
    time.sleep(walk_duration)

    puppy.move_stop(servo_run_time=500)
    print("Done.")


if __name__ == "__main__":
    main()
