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
