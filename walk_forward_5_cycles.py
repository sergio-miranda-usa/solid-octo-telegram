#!/usr/bin/env python3
# coding=utf8
"""
Walk forward for a configurable number of gait cycles on Hi Wonder PuppyPi.

Based on Hi Wonder PuppyPi motion control documentation:
https://docs.hiwonder.com/projects/PuppyPi/en/latest/docs/20.ROS2_Motion_Control_Course.html

Prerequisites (on the PuppyPi robot):
  1. Power on the robot and wait for the startup beep.
  2. Run from the robot's Python environment where puppypi_control is installed.

Inputs
------
--cycles, -n
    Number of complete gait cycles to walk before stopping.
    Each cycle is one full repetition of the selected gait pattern.
    Must be a positive integer. Default: 5.

--gait, -g
    Locomotion gait pattern. One of:
      Trot  - Diagonal leg pairs move together; fastest and most stable default.
      Amble - Lateral leg pairs move together; moderate speed.
      Walk  - One leg at a time with extra clearance; slowest but smoothest.
    Case-insensitive. Default: Trot.

Usage
-----
  python3 walk_forward_5_cycles.py
  python3 walk_forward_5_cycles.py --cycles 10 --gait Walk
  python3 walk_forward_5_cycles.py -n 3 -g Amble
  python3 walk_forward_5_cycles.py --help
"""

import argparse
import math
import sys
import time

import numpy as np

SUPPORTED_GAITS = ("Trot", "Amble", "Walk")

# Forward speed in cm/s (positive x = forward). Range: -20 to 20 per Hi Wonder docs.
PUPPY_MOVE = {"x": 5.0, "y": 0.0, "yaw_rate": 0.0}

DEFAULT_POSE = {
    "roll": math.radians(0),
    "pitch": math.radians(0),
    "yaw": 0.0,
    "height": -10.0,
    "x_shift": 0.5,
    "stance_x": 0.0,
    "stance_y": 0.0,
}


def parse_args():
    """Parse command-line inputs for gait cycles and gait type."""
    parser = argparse.ArgumentParser(
        description=(
            "Walk the PuppyPi quadruped forward for a chosen number of gait cycles."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  %(prog)s\n"
            "  %(prog)s --cycles 10 --gait Walk\n"
            "  %(prog)s -n 3 -g Amble\n"
        ),
    )
    parser.add_argument(
        "-n",
        "--cycles",
        type=int,
        default=5,
        metavar="N",
        help=(
            "number of complete gait cycles before stopping "
            "(positive integer; default: %(default)s)"
        ),
    )
    parser.add_argument(
        "-g",
        "--gait",
        type=parse_gait,
        default="Trot",
        metavar="TYPE",
        help=(
            "gait pattern: Trot, Amble, or Walk "
            "(case-insensitive; default: %(default)s)"
        ),
    )
    args = parser.parse_args()

    if args.cycles < 1:
        parser.error("--cycles must be a positive integer")

    return args


def parse_gait(value):
    """Normalize and validate a gait type string."""
    gait = value.strip().capitalize()
    if gait not in SUPPORTED_GAITS:
        raise argparse.ArgumentTypeError(
            f"invalid gait {value!r}; choose one of: {', '.join(SUPPORTED_GAITS)}"
        )
    return gait


def get_gait_settings(gait_name):
    """
    Return gait timing parameters and stance x_shift for the requested gait.

    Returns:
        tuple[dict, float]: (gait_config, x_shift)
    """
    if gait_name == "Trot":
        gait_config = {
            "overlap_time": 0.2,
            "swing_time": 0.3,
            "clearance_time": 0.0,
            "z_clearance": 5.0,
        }
        x_shift = -0.6
    elif gait_name == "Amble":
        gait_config = {
            "overlap_time": 0.1,
            "swing_time": 0.2,
            "clearance_time": 0.1,
            "z_clearance": 5.0,
        }
        x_shift = -0.9
    elif gait_name == "Walk":
        gait_config = {
            "overlap_time": 0.1,
            "swing_time": 0.2,
            "clearance_time": 0.3,
            "z_clearance": 5.0,
        }
        x_shift = -0.65
    else:
        raise ValueError(
            f"Unsupported gait: {gait_name!r}. Use {', '.join(SUPPORTED_GAITS)}."
        )

    return gait_config, x_shift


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


def main(cycles, gait):
    sys.path.append("/home/ubuntu/software/puppypi_control/")
    from servo_controller import setServoPulse
    from puppy_kinematics import HiwonderPuppy, PWMServoParams

    gait_config, x_shift = get_gait_settings(gait)
    pose = DEFAULT_POSE.copy()
    pose["x_shift"] = x_shift

    puppy = HiwonderPuppy(
        setServoPulse=setServoPulse,
        servoParams=PWMServoParams(),
        dof="8",
    )

    puppy.stance_config(
        stance(
            pose["stance_x"],
            pose["stance_y"],
            pose["height"],
            pose["x_shift"],
        ),
        pose["pitch"],
        pose["roll"],
    )
    puppy.gait_config(
        overlap_time=gait_config["overlap_time"],
        swing_time=gait_config["swing_time"],
        clearance_time=gait_config["clearance_time"],
        z_clearance=gait_config["z_clearance"],
    )

    puppy.start()
    puppy.move_stop(servo_run_time=500)
    time.sleep(0.5)

    cycle_time = gait_cycle_duration(gait, gait_config)
    walk_duration = cycles * cycle_time

    print(f"Gait: {gait}")
    print(f"Forward speed: {PUPPY_MOVE['x']} cm/s")
    print(f"Cycle duration: {cycle_time:.2f}s")
    print(f"Walking for {cycles} cycles ({walk_duration:.2f}s)...")

    puppy.move(
        x=PUPPY_MOVE["x"],
        y=PUPPY_MOVE["y"],
        yaw_rate=PUPPY_MOVE["yaw_rate"],
    )
    time.sleep(walk_duration)

    puppy.move_stop(servo_run_time=500)
    print("Done.")


if __name__ == "__main__":
    cli_args = parse_args()
    main(cycles=cli_args.cycles, gait=cli_args.gait)
