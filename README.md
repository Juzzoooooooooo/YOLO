# Traffic Control System — Municipality of Boac

Adaptive traffic signal controller built on a Raspberry Pi 4. Eight USB cameras feed real-time vehicle counts into an adaptive controller that drives eight 3-color traffic lights through two MCP23017 GPIO expanders. A Raspberry Pi Pico reads eight HC-SR04 ultrasonic sensors for stop-line presence confirmation.

---

## Hardware

| Component | Quantity | Role |
|-----------|----------|------|
| Raspberry Pi 4 Model B | 1 | Main controller, web server, YOLO inference |
| Raspberry Pi Pico / Pico 2 | 1 | Ultrasonic sensor polling via USB serial |
| MCP23017 GPIO Expander | 2 | 24 traffic-light outputs (0x20 and 0x21) |
| HC-SR04 Ultrasonic Sensor | 8 | Stop-line vehicle presence |
| 3-color Traffic Light Module | 8 | Red / Yellow / Green signal heads |
| USB Webcam | 8 | Vehicle detection via YOLOv4-tiny |
| 8-port Powered USB Hub | 1 | Webcam connectivity and power |

---

## Quick Start

### Requirements

- Python 3.9+
- Node.js 18+

### 1 — Backend

```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs at **http://localhost:8000**

### 2 — Frontend

```powershell
cd frontend
npm install
npm run dev
```

Dashboard runs at **http://localhost:5173**

### 3 — Login

| Field | Value |
|-------|-------|
| Username | `admin` |
| Password | `admin123` |

Change the password after first login via the Settings page.

---

## Pico Firmware

Flash `pico/main.py` to the Raspberry Pi Pico using Thonny:

1. Hold **BOOTSEL** and connect the Pico via USB — it appears as a drive (`RPI-RP2`).
2. In Thonny: **Run → Configure interpreter → MicroPython (Raspberry Pi Pico) → Install MicroPython**.
3. Open `pico/main.py` and save it to the Pico as `main.py`.

The Pico will automatically start sending ultrasonic readings over USB serial on every boot.

---

## Configuration

All hardware settings are saved in the SQLite database and restored on every restart — no need to edit `.env` after the first setup.

| Setting | Default | Description |
|---------|---------|-------------|
| `HARDWARE_ENABLED` | `False` | Enable physical hardware mode |
| `MCP_OUTPUT_ENABLED` | `False` | Enable MCP23017 signal output |
| `PICO_SERIAL_ENABLED` | `False` | Enable Pico USB serial reader |
| `PICO_SERIAL_PORT` | `/dev/ttyACM0` | Pico serial port |
| `DEMO_MODE` | `True` | Load sample data on startup |

To enable hardware on the Raspberry Pi, set these in `backend/.env`:

```env
HARDWARE_ENABLED=True
MCP_OUTPUT_ENABLED=True
PICO_SERIAL_ENABLED=True
PICO_SERIAL_PORT=/dev/ttyACM0
```

Or configure them directly from the Hardware page in the dashboard — settings are saved to the database automatically.

---

## System Architecture

```
USB Webcams (×8)
    │
    ▼
Camera Workers (YOLOv4-tiny / background subtraction)
    │  vehicle count per lane
    ▼
Adaptive Traffic Controller  ◄── Ultrasonic presence (Pico → USB serial)
    │  signal phases
    ▼
SignalOutput (MCP23017 via I2C)
    │
    ▼
Traffic Light Modules (×8)
```

The controller runs a demand-score state machine:

```
score = (camera_count × 3) + (ultrasonic_present ? 5 : 0) + (waiting_seconds × 0.25)

IDLE → GREEN (highest score lane) → YELLOW (3 s) → ALL_RED (2 s) → next lane
```

Only one channel can be GREEN or YELLOW at a time. Any hardware output failure forces all channels to RED immediately.

---

## Project Structure

```
YOLO/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI route handlers
│   │   ├── control/        # Adaptive traffic controller
│   │   ├── core/           # Config, database, startup
│   │   ├── detection/      # Camera workers, YOLO detector
│   │   ├── hardware/       # MCP23017 output, Pico serial
│   │   ├── models/         # SQLAlchemy database models
│   │   ├── simulation/     # Traffic simulation engine
│   │   └── main.py
│   ├── yolov4-tiny.weights
│   ├── yolov4-tiny.cfg
│   ├── coco.names
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/     # Layout, camera cards
│       ├── context/        # Auth context
│       ├── pages/          # Dashboard, Analytics, Reports, Settings
│       ├── services/       # Axios API client
│       └── types/          # TypeScript interfaces
├── pico/
│   └── main.py             # MicroPython firmware for HC-SR04 sensors
├── HARDWARE_PINOUT.md      # Full wiring reference
└── README.md
```

---

## Database

SQLite — file located at `backend/traffic_control.db`.

| Table | Contents |
|-------|----------|
| `admin_users` | Login credentials (hashed) |
| `camera_assignments` | Saved camera → lane mappings |
| `hardware_config` | Saved MCP23017 and Pico settings |
| `intersections` | Intersection locations in Boac |
| `scenarios` | Traffic density scenarios |
| `simulation_runs` | Simulation results |
| `traffic_measurements` | Per-second simulation metrics |

View with **DB Browser for SQLite**: https://sqlitebrowser.org

---

## API

Swagger UI: **http://localhost:8000/docs**

Key endpoints:

```
POST /api/auth/login                      Login
GET  /api/hardware/status                 Live channel and sensor status
POST /api/hardware/config/mcp             Save MCP23017 config
POST /api/hardware/config/pico            Save Pico serial config
GET  /api/detection/cameras/status        Camera worker status
POST /api/detection/cameras/{n}/start     Start a camera worker
POST /api/detection/cameras/{n}/stop      Stop a camera worker
POST /api/hardware/controller/start       Start adaptive controller
POST /api/hardware/controller/stop        Stop adaptive controller (all red)
GET  /api/analytics/summary               Traffic summary statistics
GET  /api/analytics/comparison            Fixed vs adaptive comparison
```

---

## Wiring Reference

See **HARDWARE_PINOUT.md** for the complete pin assignment table including:
- Raspberry Pi 4 → MCP23017 I2C connections
- Pico GPIO → HC-SR04 sensor pairs (GP2–GP17)
- MCP23017 → traffic light output mapping
- ECHO voltage divider circuit for 5 V → 3.3 V protection

---

## Safety Notes

- Keep `MCP_OUTPUT_ENABLED=False` until wiring is verified with a multimeter.
- Install a 1 kΩ / 2 kΩ voltage divider on every HC-SR04 ECHO line before connecting to the Pico.
- Use transistor or driver stages between MCP23017 outputs and traffic light modules.
- Connect all grounds together (Pi, Pico, MCP23017, driver circuit, power supply).
- Test one sensor and one traffic light before connecting all eight channels.
