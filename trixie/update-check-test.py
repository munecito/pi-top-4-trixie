# Tests the answers of pitop-update-check.py with pretend apt output. Needs no pi-top: python3 update-check-test.py
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("check", Path(__file__).with_name("pitop-update-check.py"))
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def inst(name, old, new):
    return f"Inst {name} [{old}] ({new} Debian:13 [arm64])\nConf {name} ({new} Debian:13 [arm64])\n"


CASES = [
    ("nothing waiting", "", {}, "SAFE"),
    ("ordinary updates", inst("curl", "8.1-1", "8.2-1") + inst("bluez", "5.82-1.1+rpt3", "5.82-1.1+rpt4"), {}, "SAFE"),
    ("Python point release", inst("python3.13", "3.13.5-2", "3.13.6-1"), {}, "SAFE"),
    ("new series of a needed part", inst("network-manager", "1.52.1-1", "1.54.0-1"), {}, "LOOK FIRST"),
    ("new kernel series", inst("linux-image-rpi-v8", "1:6.18.65-1+rpt1", "1:6.20.1-1+rpt1"), {}, "LOOK FIRST"),
    ("new 0.x version", inst("liblgpio1", "0.2.2-1~rpt1", "0.2.3-1~rpt1"), {}, "LOOK FIRST"),
    ("new boot firmware", inst("raspi-firmware", "1:1.20260915-1", "1:1.20261001-1"), {}, "LOOK FIRST"),
    ("new bootloader", inst("rpi-eeprom", "28.20-1", "28.21-1"), {}, "LOOK FIRST"),
    ("something removed", "Remv nano [8.4-1]\n", {}, "LOOK FIRST"),
    ("pi-top held back", "", {"pi-topd": ("5.7.0-2+trixie3", "5.8.0-1")}, "LOOK FIRST"),
    ("pi-top would be replaced", inst("pt-miniscreen", "7.13.0-1+trixie3", "7.14.0-1"),
     {"pt-miniscreen": ("7.13.0-1+trixie3", "7.14.0-1")}, "WAIT"),
    ("needed part removed", "Remv python3-rpi-lgpio [0.6-0]\n", {}, "WAIT"),
    ("new Python series", inst("python3", "3.13.5-1", "3.14.1-1"), {}, "WAIT"),
]

failed = 0
for title, simulation, pitop, wanted in CASES:
    result = check.judge(simulation, pitop)
    ok = result["answer"] == wanted
    failed += not ok
    print("ok  " if ok else "FAIL", title, "->", result["answer"], result["pitop"], result["os"], result["reasons"])

# With no network, a name lookup can hang: the answer must still come in time.
real_reachable, real_output, real_connect = check.reachable, check.output, check.socket.create_connection
check.output = lambda *c: "http://a.invalid/debian/ https://b.invalid/debian/"
check.socket.create_connection = lambda *a: check.time.sleep(60)
started = check.time.monotonic()
ok = check.reachable(patience=1) is False and check.time.monotonic() - started < 3
failed += not ok
print("ok  " if ok else "FAIL", "a hanging lookup is given up")
check.reachable, check.output, check.socket.create_connection = real_reachable, real_output, real_connect

# A failed download must never count as a finished check, and only "no store answers" means offline.
for stderr, stores, wanted in [("W: Failed to fetch", False, "internet"), ("W: Failed to fetch", True, "failed"),
                               ("E: Could not get lock /var/lib/apt/lists/lock", True, "busy"),
                               ("not reached: no store answers", False, "internet")]:
    check.run = lambda *c, **k: check.subprocess.CompletedProcess(c, 100, "", stderr)
    check.reachable = lambda: stores
    result = check.check()
    ok = result == {"error": wanted}
    failed += not ok
    print("ok  " if ok else "FAIL", "apt-get update fails ->", result)

print(f"{failed} failed")
raise SystemExit(bool(failed))
