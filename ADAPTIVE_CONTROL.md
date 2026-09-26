# Adaptive Camera and Ultrasonic Control

The live controller coordinates ten monitored lanes as one system. It does not allow individual lights to make independent decisions.

## Data Flow

```text
Persistent camera workers → vehicle count ─┐
                                           ├→ lane demand score
Pico ultrasonic sensors → stop-line call ──┤
                                           │
Lane waiting time → starvation priority ───┘
                                           ↓
                              central phase controller
                                           ↓
                         green → yellow → all-red sequence
                                           ↓
                           two MCP23017 output expanders
```

## Camera Role

Each active webcam is assigned to one lane from the Vehicle Detection page. Its backend worker continues processing even when the page is closed.

The controller uses the camera count as its main measure of lane demand. If multiple cameras are assigned to the same lane, it uses the highest current count instead of adding overlapping views together.

The powered hub supports camera indices 0 through 7. Linux camera indices may not match physical hub port numbers, so confirm them with:

```bash
v4l2-ctl --list-devices
```

## Ultrasonic Role

One HC-SR04 sensor is assigned to each lane. It is a stop-line presence detector, not a full queue counter.

The sensor:

- Creates demand when a waiting vehicle is close to the stop line.
- Confirms a vehicle when the camera view is blocked or incorrect.
- Allows minimum service if a camera is unavailable.
- Helps identify when the lane clears during green.
- Becomes inactive automatically when telemetry is stale.

The Pico triggers sensors sequentially to reduce ultrasonic crosstalk. The global presence threshold must be calibrated for the model layout.

## Demand Score

The prototype score combines:

```text
(camera vehicle count × 3)
+ 5 when fresh ultrasonic presence is active
+ (waiting seconds × 0.25)
```

Waiting time continuously increases the score so a lightly used lane cannot be ignored forever.

## Safe State Machine

The default policy permits only one lane to be green or yellow at a time. This is conservative because the physical conflict geometry has not been defined.

```text
GREEN
  ↓ minimum/demand/max-green decision
YELLOW
  ↓ fixed yellow interval
ALL RED
  ↓ fixed clearance interval
NEXT GREEN or IDLE ALL RED
```

The active lane keeps green when it still has traffic and no other lane is waiting. When another lane requests service, demand determines the desired green duration and maximum green guarantees a transfer.

Stopping the controller commands every channel red. Any detected physical output error also stops adaptive decisions and attempts all red.

## Physical Output Safety

Physical MCP23017 writes are intentionally disabled by default:

```env
HARDWARE_ENABLED=False
MCP_OUTPUT_ENABLED=False
```

Before enabling them:

1. Install one 5 V-to-3.3 V divider or level shifter on every HC-SR04 ECHO line.
2. Identify whether the traffic-light modules are common-anode or common-cathode.
3. Install suitable current-limited driver circuitry.
4. Confirm the correct `MCP_ACTIVE_HIGH` value.
5. Detect both expanders at `0x20` and `0x21`.
6. Test one module and verify red, yellow, green, and all-off behavior.
7. Run an all-red test across all ten modules.

Only after those tests should the Raspberry Pi environment use:

```env
HARDWARE_ENABLED=True
MCP_OUTPUT_ENABLED=True
PICO_SERIAL_ENABLED=True
```

Software cannot guarantee all-red after loss of power, a broken I2C wire, or failed output hardware. A real installation requires external fail-safe circuitry. This project remains a prototype and must not control a public-road intersection.

## API Endpoints

```text
GET  /api/hardware/status
POST /api/hardware/controller/start
POST /api/hardware/controller/stop
POST /api/hardware/ultrasonic

GET  /api/detection/cameras/status
POST /api/detection/cameras/{index}/start?lane_id={lane}
POST /api/detection/cameras/{index}/stop
WS   /api/detection/cameras/{index}/stream
```

Direct signal commands are rejected so callers cannot bypass conflict protection, yellow, or all-red clearance.
