# Motoron Tank Drive

Python tank-drive control for a Raspberry Pi robot using a [Pololu Motoron](https://www.pololu.com/category/287) dual-motor I2C controller (for example the M2H Pi HAT or M2T I2C board).

## Setup

1. Enable I2C on the Raspberry Pi (`sudo raspi-config` → Interface Options → I2C).
2. Add your user to the `i2c` group so scripts can access `/dev/i2c-1` without `sudo`.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Import the motion functions and initialize the controller once before driving:

```python
import tank_drive

tank_drive.init()          # optional: bus=1, address=16, invert_left=False, invert_right=False
tank_drive.forward(400)    # speed 0-800
tank_drive.back(400)
tank_drive.left(300)
tank_drive.right(300)
tank_drive.stop()
```

If a motor runs backward when it should run forward, pass `invert_left=True` or `invert_right=True` to `init()`.

Run the built-in demo sequence:

```bash
python3 tank_drive.py
```

## Motion functions

| Function | Description |
| --- | --- |
| `init(...)` | Connect to the Motoron and configure motors 1 (left) and 2 (right). |
| `forward(speed)` | Both tracks forward. |
| `back(speed)` | Both tracks backward. |
| `left(speed)` | Pivot left (left track reverse, right track forward). |
| `right(speed)` | Pivot right (left track forward, right track reverse). |
| `stop()` | Stop both motors. |

`speed` is an integer from `0` to `800`, matching the Motoron firmware range.

## REST API

`tank_drive_api.py` exposes the same motion functions over HTTP using FastAPI.

Start the server:

```bash
python3 tank_drive_api.py
```

By default it listens on `0.0.0.0:8000`. Override with `TANK_DRIVE_HOST` and `TANK_DRIVE_PORT`.

On startup the server initializes the Motoron using these optional environment variables:

- `MOTORON_BUS` (default `1`)
- `MOTORON_ADDRESS` (default `16`)
- `MOTORON_INVERT_LEFT` (`true`/`false`)
- `MOTORON_INVERT_RIGHT` (`true`/`false`)

### Endpoints

| Method | Path | Body | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | — | Health check |
| `POST` | `/init` | Motoron init options | Re-initialize the controller |
| `POST` | `/forward` | `{"speed": 400}` | Drive forward |
| `POST` | `/back` | `{"speed": 400}` | Drive backward |
| `POST` | `/left` | `{"speed": 300}` | Turn left |
| `POST` | `/right` | `{"speed": 300}` | Turn right |
| `POST` | `/stop` | — | Stop both motors |

### Example requests

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/forward \
  -H "Content-Type: application/json" \
  -d '{"speed": 400}'

curl -X POST http://localhost:8000/stop
```

Interactive API docs are available at `http://localhost:8000/docs`.

## Web control page

`tank_drive_web.py` serves a browser-based control page with a live Pi camera stream and a D-pad for driving.

Install the Pi camera library on Raspberry Pi OS:

```bash
sudo apt install python3-picamera2
```

Start the web server:

```bash
python3 tank_drive_web.py
```

Open `http://<pi-ip-address>:8080` in a browser. Override the host and port with `TANK_DRIVE_WEB_HOST` and `TANK_DRIVE_WEB_PORT`.

The page includes:

- Live camera feed from the Pi camera
- Speed slider (`0`–`800`, default `400`)
- D-pad buttons for forward, back, left, and right
- Stop button and automatic stop on button release

Optional environment variables match the REST API (`MOTORON_BUS`, `MOTORON_ADDRESS`, `MOTORON_INVERT_LEFT`, `MOTORON_INVERT_RIGHT`). Set `TANK_DRIVE_DEFAULT_SPEED` to change the default slider value.

## MCP server

`tank_drive_mcp.py` exposes the same tank drive actions as MCP tools for use with MCP-compatible clients such as Cursor.

Start the server over stdio (default):

```bash
python3 tank_drive_mcp.py
```

Or run over HTTP:

```bash
TANK_DRIVE_MCP_TRANSPORT=http python3 tank_drive_mcp.py
```

By default the HTTP transport listens on `127.0.0.1:9000`. Override with `TANK_DRIVE_MCP_HOST` and `TANK_DRIVE_MCP_PORT`.

### Tools

| Tool | Description |
| --- | --- |
| `health` | Health check |
| `initialize_motoron` | Initialize or re-initialize the Motoron |
| `forward` | Drive forward (`speed` 0–800) |
| `back` | Drive backward (`speed` 0–800) |
| `left` | Turn left (`speed` 0–800) |
| `right` | Turn right (`speed` 0–800) |
| `stop` | Stop both motors |

### Cursor configuration

Add this to your MCP settings, adjusting the script path as needed:

```json
{
  "mcpServers": {
    "tank-drive": {
      "command": "python3",
      "args": ["/home/pi/solid-octo-telegram/tank_drive_mcp.py"]
    }
  }
}
```
