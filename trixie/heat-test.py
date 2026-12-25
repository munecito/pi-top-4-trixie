# Works all 4 cores for up to 4 minutes, then watches 45 seconds of cooling. Stops the work at 80 C. Reads the hub, writes nothing to it.
import multiprocessing as mp, re, subprocess, time
from pitop.common.i2c_device import I2CDevice
from pitop.miniscreen import Miniscreen
src = open("/usr/lib/python3/dist-packages/pitopd/pthub3/internal/hardware.py").read()
reg = int(re.search(r"CTRL__RASPI_CPU_TEMP\s*=\s*(\w+)", src)[1], 0)
def burn():
    x = 1.0001
    while True: x = x * 1.0000001 % 7
temp = lambda: int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000
hub = I2CDevice("/dev/i2c-1", 0x11); hub.set_delays(0.001, 0.001); hub.connect()
ms = Miniscreen(); w = [mp.Process(target=burn, daemon=True) for _ in range(4)]
def line(t0, phase):
    t = temp(); f = hub.read_unsigned_byte(0x16); c = hub.read_unsigned_byte(reg)
    print("%4d s %-7s Pi %.1f C, hub was told %d C, fan register 0x%02x (speed %d)" % (time.time() - t0, phase, t, c, f, f & 15), flush=True)
    ms.display_multiline_text("%s %d C fan %d" % (phase, t, f & 15), font_size=18); return t
t0 = time.time(); line(t0, "start"); [p.start() for p in w]
try:
    while time.time() - t0 < 240:
        time.sleep(10)
        if line(t0, "working") >= 80: print("80 C reached: work stopped"); break
finally: [p.terminate() for p in w]
e = time.time()
while time.time() - e < 45: time.sleep(9); line(t0, "cooling")
print(subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True).stdout)
