#!/usr/bin/python3
# Keeps the pi-top [4] fan at least at a chosen speed (1 to 9), and faster when the Pi gets hot. The hub only knows "automatic" or a
# fixed speed, so this sets the speed itself. When it stops, or with the argument "auto", the fan goes back to the hub's automatic.
import signal
import sys
import time

from pitop.common.i2c_device import I2CDevice

FAN = 0x16  # hub register: 0x00 is automatic, 0x80 + speed is a fixed speed
# (from this temperature in C, at least this speed). Stronger than the hub's automatic, which used speed 2 at 55 C.
HOT = ((70, 9), (65, 7), (60, 5), (50, 3))


def needed(temperature):
    return next((speed for limit, speed in HOT if temperature >= limit), 0)


def main(argument):
    hub = I2CDevice("/dev/i2c-1", 0x11)
    hub.set_delays(0.001, 0.001)
    hub.connect()
    if argument == "auto":
        hub.write_byte(FAN, 0x00)
        return
    floor = int(argument)
    assert 1 <= floor <= 9
    for stop in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(stop, lambda *_: sys.exit(0))
    speed = floor
    try:
        while True:
            temperature = int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
            # go up at once, but only come down when 3 C cooler, so the fan does not keep changing
            speed = max(floor, needed(temperature), min(speed, needed(temperature + 3)))
            hub.write_byte(FAN, 0x80 | speed)
            time.sleep(5)
    finally:
        hub.write_byte(FAN, 0x00)


if __name__ == "__main__":
    main(sys.argv[1])
