#!/usr/bin/env python3
"""MCP server for Motoron tank drive control."""

from __future__ import annotations

import os
from typing import Any

import tank_drive
from fastmcp import FastMCP
from fastmcp.server.lifespan import lifespan

MAX_MOTOR_SPEED = tank_drive.MAX_MOTOR_SPEED


def _env_bool(name: str) -> bool:
    return os.environ.get(name, "").lower() in {"1", "true", "yes"}


def _startup_init() -> None:
    tank_drive.init(
        bus=int(os.environ.get("MOTORON_BUS", "1")),
        address=int(os.environ.get("MOTORON_ADDRESS", "16")),
        invert_left=_env_bool("MOTORON_INVERT_LEFT"),
        invert_right=_env_bool("MOTORON_INVERT_RIGHT"),
    )


def _motion_result(action: str, speed: int | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"action": action}
    if speed is not None:
        result["speed"] = speed
    return result


@lifespan
async def app_lifespan(_server):
    _startup_init()
    try:
        yield {"initialized": True}
    finally:
        tank_drive.stop()


mcp = FastMCP(
    name="Tank Drive",
    instructions=(
        "Control a two-motor tank drive robot connected to a Pololu Motoron board. "
        "Use forward, back, left, and right with a speed from 0 to 800. "
        "Call stop when movement should end."
    ),
    lifespan=app_lifespan,
)


@mcp.tool
def health() -> dict[str, str]:
    """Check that the MCP server is running."""
    return {"status": "ok"}


@mcp.tool
def initialize_motoron(
    bus: int = 1,
    address: int = 16,
    invert_left: bool = False,
    invert_right: bool = False,
    max_acceleration: int = 140,
    max_deceleration: int = 300,
) -> dict[str, str]:
    """Initialize or re-initialize the Motoron controller."""
    tank_drive.init(
        bus=bus,
        address=address,
        invert_left=invert_left,
        invert_right=invert_right,
        max_acceleration=max_acceleration,
        max_deceleration=max_deceleration,
    )
    return {"status": "initialized"}


def _run_motion(action: str, speed: int) -> dict[str, Any]:
    handlers = {
        "forward": tank_drive.forward,
        "back": tank_drive.back,
        "left": tank_drive.left,
        "right": tank_drive.right,
    }
    handlers[action](speed)
    return _motion_result(action, speed)


@mcp.tool
def forward(speed: int) -> dict[str, Any]:
    """Drive both tracks forward. Speed must be between 0 and 800."""
    return _run_motion("forward", speed)


@mcp.tool
def back(speed: int) -> dict[str, Any]:
    """Drive both tracks backward. Speed must be between 0 and 800."""
    return _run_motion("back", speed)


@mcp.tool
def left(speed: int) -> dict[str, Any]:
    """Turn left in place. Speed must be between 0 and 800."""
    return _run_motion("left", speed)


@mcp.tool
def right(speed: int) -> dict[str, Any]:
    """Turn right in place. Speed must be between 0 and 800."""
    return _run_motion("right", speed)


@mcp.tool
def stop() -> dict[str, Any]:
    """Stop both drive motors."""
    tank_drive.stop()
    return _motion_result("stop")


if __name__ == "__main__":
    transport = os.environ.get("TANK_DRIVE_MCP_TRANSPORT", "stdio")
    if transport == "http":
        host = os.environ.get("TANK_DRIVE_MCP_HOST", "127.0.0.1")
        port = int(os.environ.get("TANK_DRIVE_MCP_PORT", "9000"))
        mcp.run(transport="http", host=host, port=port)
    else:
        mcp.run()
