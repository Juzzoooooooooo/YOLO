# Hardware Pin Assignment

This document defines the recommended pin assignment for the Raspberry Pi 4, Raspberry Pi Pico or Pico 2, ten HC-SR04 ultrasonic sensors, two MCP23017 GPIO expanders, and ten 3-color traffic-light modules.

## System Connections

```text
HC-SR04 sensors → Raspberry Pi Pico / Pico 2
Raspberry Pi Pico / Pico 2 → USB → Raspberry Pi 4
Raspberry Pi 4 → I2C → MCP23017 #1 and #2
MCP23017 outputs → driver circuits → traffic-light modules
USB webcams → powered USB hub → Raspberry Pi 4
```

## 1. Raspberry Pi 4 to MCP23017

Connect both MCP23017 boards to the same Raspberry Pi I2C bus.

| Pi physical pin | Pi signal | MCP23017 connection |
|---:|---|---|
| 1 | 3.3 V | VDD, IC pin 9 |
| 3 | GPIO2 / SDA | SDA, IC pin 13 |
| 5 | GPIO3 / SCL | SCL, IC pin 12 |
| 6 | Ground | VSS, IC pin 10 |

Connect each MCP23017 `RESET` pin 18 to 3.3 V through a 10 kΩ pull-up resistor.

MCP23017 pins 11 and 14 are not connected on the I2C version and should be left unconnected.

### MCP23017 I2C Addresses

| Expander | A0, pin 15 | A1, pin 16 | A2, pin 17 | I2C address |
|---|---|---|---|---|
| MCP23017 #1 | Ground | Ground | Ground | `0x20` |
| MCP23017 #2 | 3.3 V | Ground | Ground | `0x21` |

The address pins must not be left floating.

## 2. Raspberry Pi Pico to HC-SR04 Sensors

The following assignment reserves GP0 and GP1 for future serial use and assigns GP2 through GP21 to the ten ultrasonic sensors.

| Sensor | TRIG GPIO | Pico physical pin | ECHO GPIO | Pico physical pin |
|---:|---|---:|---|---:|
| 1 | GP2 | 4 | GP3 | 5 |
| 2 | GP4 | 6 | GP5 | 7 |
| 3 | GP6 | 9 | GP7 | 10 |
| 4 | GP8 | 11 | GP9 | 12 |
| 5 | GP10 | 14 | GP11 | 15 |
| 6 | GP12 | 16 | GP13 | 17 |
| 7 | GP14 | 19 | GP15 | 20 |
| 8 | GP16 | 21 | GP17 | 22 |
| 9 | GP18 | 24 | GP19 | 25 |
| 10 | GP20 | 26 | GP21 | 27 |

This mapping applies to the non-wireless Raspberry Pi Pico and Pico 2 pinout.

### HC-SR04 Power

- Connect every HC-SR04 `VCC` pin to a regulated 5 V power rail.
- Connect every HC-SR04 `GND` pin to the common ground rail.
- Connect the Pico ground, sensor ground, Raspberry Pi ground, and signal-driver ground together.
- Do not power all ten sensors from the Pico 3.3 V output.

### ECHO Voltage Protection

The HC-SR04 ECHO output is approximately 5 V and must not connect directly to a Pico GPIO. Install one voltage divider or level shifter per sensor.

Example divider:

```text
HC-SR04 ECHO ── 1 kΩ ──┬── Pico ECHO GPIO
                        |
                       2 kΩ
                        |
                       GND
```

A 10 kΩ upper resistor and 20 kΩ lower resistor may also be used for the same divider ratio.

Trigger the sensors sequentially in firmware to reduce ultrasonic crosstalk between nearby sensors.

## 3. MCP23017 to Traffic-Light Modules

Each traffic-light module uses three outputs in this order:

```text
Red → Yellow → Green
```

Five traffic-light modules are assigned to each MCP23017. The values in parentheses are the physical IC pin numbers for the 28-pin SPDIP, SOIC, or SSOP package.

| Traffic light | Expander | Red output | Yellow output | Green output |
|---:|---|---|---|---|
| 1 | MCP23017 #1, `0x20` | GPA0 (21) | GPA1 (22) | GPA2 (23) |
| 2 | MCP23017 #1, `0x20` | GPA3 (24) | GPA4 (25) | GPA5 (26) |
| 3 | MCP23017 #1, `0x20` | GPA6 (27) | GPA7 (28) | GPB0 (1) |
| 4 | MCP23017 #1, `0x20` | GPB1 (2) | GPB2 (3) | GPB3 (4) |
| 5 | MCP23017 #1, `0x20` | GPB4 (5) | GPB5 (6) | GPB6 (7) |
| 6 | MCP23017 #2, `0x21` | GPA0 (21) | GPA1 (22) | GPA2 (23) |
| 7 | MCP23017 #2, `0x21` | GPA3 (24) | GPA4 (25) | GPA5 (26) |
| 8 | MCP23017 #2, `0x21` | GPA6 (27) | GPA7 (28) | GPB0 (1) |
| 9 | MCP23017 #2, `0x21` | GPB1 (2) | GPB2 (3) | GPB3 (4) |
| 10 | MCP23017 #2, `0x21` | GPB4 (5) | GPB5 (6) | GPB6 (7) |

`GPB7`, physical IC pin 8, remains spare on each MCP23017. The system therefore uses 30 of the available 32 outputs.

If MCP23017 breakout boards are used, follow the printed `GPA0–GPA7` and `GPB0–GPB7` labels instead of counting the IC legs.

## 4. Traffic-Light Driver Requirement

Do not connect the traffic-light modules to the MCP23017 outputs until the electrical type and current requirement of the modules are confirmed.

- Determine whether the modules are common-anode or common-cathode.
- Use a suitable transistor or driver stage between every MCP23017 output and traffic-light input.
- Install current-limiting resistors if they are not already included on the modules.
- Use a separate regulated supply when required by the traffic-light modules.
- Connect the driver supply ground to the Raspberry Pi and MCP23017 ground.
- Configure every signal red during startup, communication loss, or controller failure.

The driver circuit depends on the exact traffic-light module. Do not select a driver only from the module's color or appearance.

## 5. Pico and Webcam Connections

### Raspberry Pi Pico

Connect the Pico to the Raspberry Pi 4 through USB. It should appear in Linux as a serial device such as:

```text
/dev/ttyACM0
```

No additional Raspberry Pi GPIO pins are required for the Pico when USB serial is used.

### USB Webcams

Connect the webcams to the powered 8-port USB hub, then connect the hub to the Raspberry Pi 4. The webcams should appear as devices such as:

```text
/dev/video0
/dev/video1
```

The hub must use its dedicated power supply.

## 6. Hardware Verification

Enable I2C with `raspi-config`, then check the expanders:

```bash
i2cdetect -y 1
```

The scan should show both addresses:

```text
20
21
```

Check the Pico connection:

```bash
ls /dev/ttyACM*
```

Check the webcams:

```bash
v4l2-ctl --list-devices
```

## 7. Before Applying Power

- Verify that the Raspberry Pi and Pico GPIO signals never receive 5 V.
- Verify all ten ECHO voltage dividers with a multimeter.
- Check both MCP23017 addresses before connecting the traffic lights.
- Check the traffic-light driver polarity using one module first.
- Confirm that all grounds are connected together.
- Test one sensor and one traffic light before connecting all ten channels.
- Keep `HARDWARE_ENABLED=False` until the wiring tests pass.

## Reference Documentation

- [Raspberry Pi GPIO documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html)
- [Official Raspberry Pi Pico and Pico 2 pinout](https://datasheets.raspberrypi.com/pico/Pico-2-Pinout.pdf)
- [Microchip MCP23017 datasheet](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/20001952C.pdf)
