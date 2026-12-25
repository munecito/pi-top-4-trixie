# Runs the hub's fan from the first to the last speed given, 6 seconds each, then always puts it back on automatic.
import signal, sys, time
from pitop.common.i2c_device import I2CDevice
from pitop.miniscreen import Miniscreen
a, b = int(sys.argv[1]), int(sys.argv[2]); assert 0 <= a <= b <= 9
for s in (signal.SIGTERM, signal.SIGHUP): signal.signal(s, lambda *x: sys.exit(1))
hub = I2CDevice("/dev/i2c-1", 0x11); hub.set_delays(0.001, 0.001); hub.connect(); ms = Miniscreen()
read = lambda: hub.read_unsigned_byte(0x16)
temp = lambda: int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
print("before: 0x%02x" % read(), flush=True)
try:
    for v in range(a, b + 1):
        hub.write_byte(0x16, 0x80 | v); ms.display_multiline_text("Manual fan speed %d" % v, font_size=18); time.sleep(6)
        print("speed %d: register 0x%02x, Pi %.1f C" % (v, read(), temp()), flush=True)
finally:
    hub.write_byte(0x16, 0x00); time.sleep(3); print("after: 0x%02x (automatic if below 0x80)" % read(), flush=True)
    ms.display_multiline_text("Fan automatic", font_size=18); time.sleep(3)
