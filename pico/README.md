# Pico Ultrasonic Firmware

Copy `main.py` to a Raspberry Pi Pico or Pico 2 running MicroPython. The firmware reads all ten HC-SR04 sensors sequentially and sends newline-delimited JSON through USB serial.

## Safety

Each HC-SR04 ECHO output is approximately 5 V. Install a divider or level shifter on every ECHO line before connecting it to a Pico GPIO.

## Installation

1. Install MicroPython on the Pico.
2. Open `pico/main.py` in Thonny.
3. Save it to the Pico as `main.py`.
4. Connect the Pico to the Raspberry Pi 4 through USB.
5. Confirm the device appears:

```bash
ls /dev/ttyACM*
```

6. Configure `backend/.env`:

```env
PICO_SERIAL_ENABLED=True
PICO_SERIAL_PORT=/dev/ttyACM0
PICO_BAUD_RATE=115200
ULTRASONIC_PRESENCE_THRESHOLD_CM=35
```

The threshold must be calibrated for the physical sensor placement. One sensor provides stop-line presence; it does not accurately count an entire queue.
