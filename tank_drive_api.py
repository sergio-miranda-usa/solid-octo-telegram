#!/usr/bin/env python3
"""REST API for Motoron tank drive control."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Literal

import tank_drive
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

MAX_MOTOR_SPEED = tank_drive.MAX_MOTOR_SPEED


class InitRequest(BaseModel):
    bus: int = 1
    address: int = 16
    invert_left: bool = False
    invert_right: bool = False
    max_acceleration: int = 140
    max_deceleration: int = 300


class SpeedRequest(BaseModel):
    speed: int = Field(..., ge=0, le=MAX_MOTOR_SPEED)


class MotionResponse(BaseModel):
    action: str
    speed: int | None = None


def _startup_init() -> None:
    tank_drive.init(
        bus=int(os.environ.get("MOTORON_BUS", "1")),
        address=int(os.environ.get("MOTORON_ADDRESS", "16")),
        invert_left=os.environ.get("MOTORON_INVERT_LEFT", "").lower() in {"1", "true", "yes"},
        invert_right=os.environ.get("MOTORON_INVERT_RIGHT", "").lower() in {"1", "true", "yes"},
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    _startup_init()
    yield
    tank_drive.stop()


app = FastAPI(
    title="Motoron Tank Drive API",
    description="REST endpoints for forward, back, left, right, and stop motion.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/init")
def initialize(request: InitRequest) -> dict[str, str]:
    try:
        tank_drive.init(
            bus=request.bus,
            address=request.address,
            invert_left=request.invert_left,
            invert_right=request.invert_right,
            max_acceleration=request.max_acceleration,
            max_deceleration=request.max_deceleration,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {"status": "initialized"}


def _run_motion(action: Literal["forward", "back", "left", "right"], speed: int) -> MotionResponse:
    handlers = {
        "forward": tank_drive.forward,
        "back": tank_drive.back,
        "left": tank_drive.left,
        "right": tank_drive.right,
    }

    try:
        handlers[action](speed)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return MotionResponse(action=action, speed=speed)


@app.post("/forward", response_model=MotionResponse)
def forward(request: SpeedRequest) -> MotionResponse:
    return _run_motion("forward", request.speed)


@app.post("/back", response_model=MotionResponse)
def back(request: SpeedRequest) -> MotionResponse:
    return _run_motion("back", request.speed)


@app.post("/left", response_model=MotionResponse)
def left(request: SpeedRequest) -> MotionResponse:
    return _run_motion("left", request.speed)


@app.post("/right", response_model=MotionResponse)
def right(request: SpeedRequest) -> MotionResponse:
    return _run_motion("right", request.speed)


@app.post("/stop", response_model=MotionResponse)
def stop() -> MotionResponse:
    try:
        tank_drive.stop()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return MotionResponse(action="stop")


if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("TANK_DRIVE_HOST", "0.0.0.0")
    port = int(os.environ.get("TANK_DRIVE_PORT", "8000"))
    uvicorn.run("tank_drive_api:app", host=host, port=port, reload=False)
