#!/usr/bin/env python3
"""Tank drive control for a dual-motor robot using a Pololu Motoron I2C board."""

from __future__ import annotations

import motoron

# Motoron firmware accepts speeds from -800 to 800.
MAX_MOTOR_SPEED = 800

LEFT_MOTOR = 1
RIGHT_MOTOR = 2

_controller: motoron.MotoronI2C | None = None
_invert_left = False
_invert_right = False


def init(
    bus: int = 1,
    address: int = 16,
    *,
    invert_left: bool = False,
    invert_right: bool = False,
    max_acceleration: int = 140,
    max_deceleration: int = 300,
) -> None:
    """Initialize the Motoron controller and configure both drive motors."""
    global _controller, _invert_left, _invert_right

    mc = motoron.MotoronI2C(bus=bus, address=address)
    mc.reinitialize()
    mc.disable_crc()
    mc.clear_reset_flag()

    for motor in (LEFT_MOTOR, RIGHT_MOTOR):
        mc.set_max_acceleration(motor, max_acceleration)
        mc.set_max_deceleration(motor, max_deceleration)

    _controller = mc
    _invert_left = invert_left
    _invert_right = invert_right


def _require_controller() -> motoron.MotoronI2C:
    if _controller is None:
        raise RuntimeError("Call tank_drive.init() before using motion functions.")
    return _controller


def _clamp_speed(speed: int) -> int:
    if not 0 <= speed <= MAX_MOTOR_SPEED:
        raise ValueError(f"speed must be between 0 and {MAX_MOTOR_SPEED}, got {speed}")
    return speed


def _apply_speeds(left: int, right: int) -> None:
    mc = _require_controller()

    if _invert_left:
        left = -left
    if _invert_right:
        right = -right

    mc.set_all_speeds(left, right)


def forward(speed: int) -> None:
    """Drive both tracks forward at the given speed (0-800)."""
    speed = _clamp_speed(speed)
    _apply_speeds(speed, speed)


def back(speed: int) -> None:
    """Drive both tracks backward at the given speed (0-800)."""
    speed = _clamp_speed(speed)
    _apply_speeds(-speed, -speed)


def left(speed: int) -> None:
    """Turn left in place by running the left track backward and right forward."""
    speed = _clamp_speed(speed)
    _apply_speeds(-speed, speed)


def right(speed: int) -> None:
    """Turn right in place by running the left track forward and right backward."""
    speed = _clamp_speed(speed)
    _apply_speeds(speed, -speed)


def stop() -> None:
    """Stop both drive motors."""
    _apply_speeds(0, 0)


if __name__ == "__main__":
    import time

    init()

    try:
        print("Forward")
        forward(400)
        time.sleep(2)

        print("Stop")
        stop()
        time.sleep(1)

        print("Back")
        back(400)
        time.sleep(2)

        print("Stop")
        stop()
        time.sleep(1)

        print("Left")
        left(300)
        time.sleep(1)

        print("Right")
        right(300)
        time.sleep(1)
    finally:
        stop()
        print("Done")
