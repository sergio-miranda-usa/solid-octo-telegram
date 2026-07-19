#!/usr/bin/env python3
"""Web control page with Pi camera stream and D-pad tank drive controls."""

from __future__ import annotations

import io
import os
import threading
from contextlib import asynccontextmanager
from typing import Iterator

import tank_drive
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

MAX_MOTOR_SPEED = tank_drive.MAX_MOTOR_SPEED
DEFAULT_SPEED = int(os.environ.get("TANK_DRIVE_DEFAULT_SPEED", "400"))

_camera = None
_camera_lock = threading.Lock()


def _startup_init() -> None:
    tank_drive.init(
        bus=int(os.environ.get("MOTORON_BUS", "1")),
        address=int(os.environ.get("MOTORON_ADDRESS", "16")),
        invert_left=os.environ.get("MOTORON_INVERT_LEFT", "").lower() in {"1", "true", "yes"},
        invert_right=os.environ.get("MOTORON_INVERT_RIGHT", "").lower() in {"1", "true", "yes"},
    )


def _start_camera() -> None:
    global _camera

    try:
        from picamera2 import Picamera2
    except ImportError as exc:
        raise RuntimeError(
            "picamera2 is required for the camera stream. "
            "On Raspberry Pi OS, run: sudo apt install python3-picamera2"
        ) from exc

    picam2 = Picamera2()
    config = picam2.create_preview_configuration(
        main={"format": "RGB888", "size": (640, 480)}
    )
    picam2.configure(config)
    picam2.start()
    _camera = picam2


def _stop_camera() -> None:
    global _camera

    if _camera is not None:
        _camera.stop()
        _camera.close()
        _camera = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    _startup_init()
    try:
        _start_camera()
    except RuntimeError:
        pass
    yield
    tank_drive.stop()
    _stop_camera()


app = FastAPI(title="Tank Drive Web Control", version="1.0.0", lifespan=lifespan)


class DriveRequest(BaseModel):
    speed: int = Field(DEFAULT_SPEED, ge=0, le=MAX_MOTOR_SPEED)


def _run_motion(action: str, speed: int) -> dict[str, str | int]:
    handlers = {
        "forward": tank_drive.forward,
        "back": tank_drive.back,
        "left": tank_drive.left,
        "right": tank_drive.right,
    }

    try:
        if action == "stop":
            tank_drive.stop()
        else:
            handlers[action](speed)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {"action": action, "speed": speed if action != "stop" else 0}


def _generate_camera_frames() -> Iterator[bytes]:
    from PIL import Image

    if _camera is None:
        raise RuntimeError("Camera is not available")

    while True:
        with _camera_lock:
            frame = _camera.capture_array()

        image = Image.fromarray(frame)
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=85)
        jpeg = buffer.getvalue()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
        )


INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tank Drive Control</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #111827;
      --panel: #1f2937;
      --text: #f9fafb;
      --accent: #3b82f6;
      --accent-active: #2563eb;
      --danger: #ef4444;
      --border: #374151;
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
    }

    main {
      max-width: 720px;
      margin: 0 auto;
      padding: 1rem;
      display: grid;
      gap: 1rem;
    }

    h1 {
      margin: 0;
      font-size: 1.5rem;
      text-align: center;
    }

    .camera-panel,
    .controls-panel {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem;
    }

    .camera-panel img {
      display: block;
      width: 100%;
      border-radius: 8px;
      background: #000;
      min-height: 240px;
      object-fit: contain;
    }

    .camera-unavailable {
      display: grid;
      place-items: center;
      min-height: 240px;
      color: #9ca3af;
      text-align: center;
      padding: 1rem;
    }

    .speed-row {
      display: grid;
      gap: 0.5rem;
      margin-bottom: 1rem;
    }

    .speed-row label {
      display: flex;
      justify-content: space-between;
      font-size: 0.95rem;
    }

    input[type="range"] {
      width: 100%;
    }

    .dpad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 0.75rem;
      max-width: 280px;
      margin: 0 auto;
    }

    .dpad button {
      aspect-ratio: 1;
      border: none;
      border-radius: 12px;
      background: var(--accent);
      color: white;
      font-size: 1.5rem;
      font-weight: 700;
      cursor: pointer;
      user-select: none;
      touch-action: manipulation;
    }

    .dpad button:active,
    .dpad button.active {
      background: var(--accent-active);
      transform: scale(0.97);
    }

    .dpad .spacer {
      visibility: hidden;
    }

    #btn-stop {
      background: var(--danger);
      font-size: 1rem;
    }

    .hint {
      margin: 1rem 0 0;
      text-align: center;
      color: #9ca3af;
      font-size: 0.9rem;
    }

    .status {
      text-align: center;
      min-height: 1.25rem;
      color: #93c5fd;
      font-size: 0.9rem;
    }
  </style>
</head>
<body>
  <main>
    <h1>Tank Drive Control</h1>

    <section class="camera-panel">
      <img id="camera" src="/camera" alt="Pi camera stream">
      <div id="camera-fallback" class="camera-unavailable" hidden>
        Camera stream unavailable. Check that a Pi camera is connected and picamera2 is installed.
      </div>
    </section>

    <section class="controls-panel">
      <div class="speed-row">
        <label for="speed">
          <span>Speed</span>
          <span id="speed-value">__DEFAULT_SPEED__</span>
        </label>
        <input id="speed" type="range" min="0" max="__MAX_SPEED__" value="__DEFAULT_SPEED__">
      </div>

      <div class="dpad">
        <div class="spacer"></div>
        <button id="btn-forward" data-action="forward" aria-label="Forward">▲</button>
        <div class="spacer"></div>

        <button id="btn-left" data-action="left" aria-label="Left">◀</button>
        <button id="btn-stop" data-action="stop" aria-label="Stop">STOP</button>
        <button id="btn-right" data-action="right" aria-label="Right">▶</button>

        <div class="spacer"></div>
        <button id="btn-back" data-action="back" aria-label="Back">▼</button>
        <div class="spacer"></div>
      </div>

      <p class="hint">Press and hold a direction button to drive. Release to stop.</p>
      <p id="status" class="status"></p>
    </section>
  </main>

  <script>
    const speedInput = document.getElementById("speed");
    const speedValue = document.getElementById("speed-value");
    const statusEl = document.getElementById("status");
    const cameraImg = document.getElementById("camera");
    const cameraFallback = document.getElementById("camera-fallback");
    const driveButtons = document.querySelectorAll(".dpad button[data-action]");

    let activeAction = null;

    speedInput.addEventListener("input", () => {
      speedValue.textContent = speedInput.value;
    });

    cameraImg.addEventListener("error", () => {
      cameraImg.hidden = true;
      cameraFallback.hidden = false;
    });

    async function sendDrive(action) {
      const speed = Number(speedInput.value);
      const options = {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      };

      if (action !== "stop") {
        options.body = JSON.stringify({ speed });
      }

      const response = await fetch(`/${action}`, options);
      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: "Request failed" }));
        throw new Error(error.detail || "Request failed");
      }

      return response.json();
    }

    function setStatus(message, isError = false) {
      statusEl.textContent = message;
      statusEl.style.color = isError ? "#fca5a5" : "#93c5fd";
    }

    async function startDrive(action, button) {
      if (action === "stop") {
        await stopDrive();
        return;
      }

      activeAction = action;
      button.classList.add("active");

      try {
        await sendDrive(action);
        setStatus(`${action} at speed ${speedInput.value}`);
      } catch (error) {
        setStatus(error.message, true);
      }
    }

    async function stopDrive() {
      const previousAction = activeAction;
      activeAction = null;
      driveButtons.forEach((button) => button.classList.remove("active"));

      try {
        await sendDrive("stop");
        if (previousAction) {
          setStatus("stopped");
        }
      } catch (error) {
        setStatus(error.message, true);
      }
    }

    for (const button of driveButtons) {
      const action = button.dataset.action;

      if (action === "stop") {
        button.addEventListener("click", stopDrive);
        continue;
      }

      button.addEventListener("pointerdown", (event) => {
        event.preventDefault();
        button.setPointerCapture(event.pointerId);
        startDrive(action, button);
      });

      button.addEventListener("pointerup", (event) => {
        event.preventDefault();
        if (activeAction === action) {
          stopDrive();
        }
      });

      button.addEventListener("pointercancel", () => {
        if (activeAction === action) {
          stopDrive();
        }
      });

      button.addEventListener("lostpointercapture", () => {
        if (activeAction === action) {
          stopDrive();
        }
      });
    }

    window.addEventListener("blur", stopDrive);
  </script>
</body>
</html>
""".replace("__MAX_SPEED__", str(MAX_MOTOR_SPEED)).replace(
    "__DEFAULT_SPEED__", str(DEFAULT_SPEED)
)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return INDEX_HTML


@app.get("/camera")
def camera() -> StreamingResponse:
    if _camera is None:
        raise HTTPException(status_code=503, detail="Camera is not available")

    return StreamingResponse(
        _generate_camera_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.post("/forward")
def forward(request: DriveRequest) -> dict[str, str | int]:
    return _run_motion("forward", request.speed)


@app.post("/back")
def back(request: DriveRequest) -> dict[str, str | int]:
    return _run_motion("back", request.speed)


@app.post("/left")
def left(request: DriveRequest) -> dict[str, str | int]:
    return _run_motion("left", request.speed)


@app.post("/right")
def right(request: DriveRequest) -> dict[str, str | int]:
    return _run_motion("right", request.speed)


@app.post("/stop")
def stop() -> dict[str, str | int]:
    return _run_motion("stop", 0)


if __name__ == "__main__":
    import uvicorn

    host = os.environ.get("TANK_DRIVE_WEB_HOST", "0.0.0.0")
    port = int(os.environ.get("TANK_DRIVE_WEB_PORT", "8080"))
    uvicorn.run("tank_drive_web:app", host=host, port=port, reload=False)
