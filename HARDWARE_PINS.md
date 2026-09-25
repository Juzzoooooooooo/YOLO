# Hardware Pin Quick Reference

This is the condensed pin list for the traffic-control system. For wiring notes,
power requirements, and verification steps, see [HARDWARE_PINOUT.md](HARDWARE_PINOUT.md).

## Raspberry Pi 4 to MCP23017

Both MCP23017 expanders share the Raspberry Pi I2C bus.

| Raspberry Pi physical pin | Raspberry Pi signal | MCP23017 connection |
|---:|---|---|
| 1 | 3.3 V | VDD, IC pin 9 |
| 3 | GPIO2 / SDA | SDA, IC pin 13 |
| 5 | GPIO3 / SCL | SCL, IC pin 12 |
| 6 | Ground | VSS, IC pin 10 |

Additional MCP23017 connections:

- `RESET`, pin 18: connect to 3.3 V through a 10 kOhm pull-up resistor.
- Pins 11 and 14: leave unconnected on the I2C version.
- Do not leave address pins A0, A1, or A2 floating.

### MCP23017 addresses

| Expander | A0, pin 15 | A1, pin 16 | A2, pin 17 | I2C address |
|---|---|---|---|---|
| MCP23017 #1 | Ground | Ground | Ground | `0x20` |
| MCP23017 #2 | 3.3 V | Ground | Ground | `0x21` |

## Raspberry Pi Pico to HC-SR04 sensors

GP0 and GP1 are reserved for future serial use.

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

## MCP23017 to traffic-light modules

Each light uses three consecutive outputs in red, yellow, green order.

| Traffic light | Expander | Red output | Yellow output | Green output |
|---:|---|---|---|---|
| 1 | `0x20` | GPA0, pin 21 | GPA1, pin 22 | GPA2, pin 23 |
| 2 | `0x20` | GPA3, pin 24 | GPA4, pin 25 | GPA5, pin 26 |
| 3 | `0x20` | GPA6, pin 27 | GPA7, pin 28 | GPB0, pin 1 |
| 4 | `0x20` | GPB1, pin 2 | GPB2, pin 3 | GPB3, pin 4 |
| 5 | `0x20` | GPB4, pin 5 | GPB5, pin 6 | GPB6, pin 7 |
| 6 | `0x21` | GPA0, pin 21 | GPA1, pin 22 | GPA2, pin 23 |
| 7 | `0x21` | GPA3, pin 24 | GPA4, pin 25 | GPA5, pin 26 |
| 8 | `0x21` | GPA6, pin 27 | GPA7, pin 28 | GPB0, pin 1 |
| 9 | `0x21` | GPB1, pin 2 | GPB2, pin 3 | GPB3, pin 4 |
| 10 | `0x21` | GPB4, pin 5 | GPB5, pin 6 | GPB6, pin 7 |

GPB7, physical pin 8, remains spare on each expander.

## USB connections

- Raspberry Pi Pico / Pico 2 to Raspberry Pi 4: USB serial; no additional Pi GPIO required.
- Webcams to Raspberry Pi 4: powered USB hub.

## Electrical safety

- Power the HC-SR04 sensors from a regulated 5 V rail.
- Reduce every HC-SR04 ECHO signal from approximately 5 V to 3.3 V with a
  voltage divider or level shifter before connecting it to the Pico.
- Use suitable transistor or driver stages between MCP23017 outputs and the
  traffic-light modules.
- Connect the Raspberry Pi, Pico, sensors, expanders, signal drivers, and power
  supplies to a common ground.
- Verify whether the traffic-light modules are common-anode or common-cathode
  before enabling physical outputs.
