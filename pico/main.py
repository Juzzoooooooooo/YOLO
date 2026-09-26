"""
Raspberry Pi Pico / Pico 2 MicroPython firmware for ten HC-SR04 sensors.

IMPORTANT: Every HC-SR04 ECHO line must pass through a 5 V-to-3.3 V
divider or level shifter before reaching the Pico GPIO.
"""

from machine import Pin, time_pulse_us
import time
import ujson


SENSOR_PINS = [
    (2, 3),
    (4, 5),
    (6, 7),
    (8, 9),
    (10, 11),
    (12, 13),
    (14, 15),
    (16, 17),
    (18, 19),
    (20, 21),
]

PRESENCE_THRESHOLD_CM = 35.0
ECHO_TIMEOUT_US = 30_000
BETWEEN_SENSORS_MS = 50


sensors = []
for trigger_gpio, echo_gpio in SENSOR_PINS:
    trigger = Pin(trigger_gpio, Pin.OUT, value=0)
    echo = Pin(echo_gpio, Pin.IN, Pin.PULL_DOWN)
    sensors.append((trigger, echo))


def measure_distance(trigger, echo):
    """Return distance in centimetres, or None after an invalid/timeout pulse."""
    trigger.value(0)
    time.sleep_us(2)
    trigger.value(1)
    time.sleep_us(10)
    trigger.value(0)

    pulse_us = time_pulse_us(echo, 1, ECHO_TIMEOUT_US)
    if pulse_us <= 0:
        return None

    distance_cm = (pulse_us * 0.0343) / 2
    if distance_cm < 2 or distance_cm > 400:
        return None
    return round(distance_cm, 2)


while True:
    readings = []
    for index, (trigger, echo) in enumerate(sensors):
        try:
            distance = measure_distance(trigger, echo)
            readings.append({
                "channel": index + 1,
                "distance_cm": distance,
                "present": (
                    distance is not None
                    and distance <= PRESENCE_THRESHOLD_CM
                ),
            })
        except Exception as error:
            readings.append({
                "channel": index + 1,
                "distance_cm": None,
                "present": False,
                "error": str(error),
            })

        # Only one sensor transmits at a time to reduce ultrasonic crosstalk.
        time.sleep_ms(BETWEEN_SENSORS_MS)

    print(ujson.dumps({"sensors": readings}))
