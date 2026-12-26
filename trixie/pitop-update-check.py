#!/usr/bin/env python3
"""Looks whether updates are waiting and whether they are likely to undo this project's fixes. It installs nothing.

Run as root (it refreshes apt's package lists): sudo pitop-update-check
The last line of output is the answer in JSON, for the menu. An answer without that line did not finish.
The reasons for the answer are written to /var/log/pitop-update-check.txt.
"""
import json
import os
import queue
import re
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

REPORT = "/var/log/pitop-update-check.txt"

# pi-top's own packages. Ours are changed copies of some of them, or files of theirs that our scripts edit.
PITOP = re.compile(r"^(pi-top|pt-|python3-pitop|further|wifi-ap)")
# What the fixes and menu pages stand on. A new series of one of these is worth reading about first.
NEEDED = re.compile(
    r"^(python3(\.\d+)?(-minimal)?|libpython3.*"
    r"|python3-(pil|lgpio|rpi-lgpio|rpi\.gpio|gpiozero|spidev|smbus2?|dbus|numpy|zmq|pyee|gevent|flask.*|qrcode)"
    r"|liblgpio1|systemd|network-manager|bluez|bluez-alsa-utils|libasound2-plugin-bluez|raspi-config|iputils-arping"
    r"|hostapd|dnsmasq.*|wlr-randr|wlopm|tailscale|linux-image-rpi-(v8|2712))$"
)
# The system's Python: a new series of it moves every Python program to a new folder of libraries.
PYTHON = re.compile(r"^(python3|python3-minimal)$")
# The Pi's firmware: any update is worth reading about first. rpi-eeprom brings bootloaders that are written to the board,
# so putting the old card back does not undo them.
FIRMWARE = re.compile(r"^(raspi-firmware|rpi-eeprom)$")
ACTION = re.compile(r"^(Inst|Remv) (\S+)(?: \[([^\]]*)\])?(?: \((\S+))?", re.M)


def run(*command, timeout=600):
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, LC_ALL="C"))


def output(*command):
    done = run(*command)
    if done.returncode != 0:
        raise RuntimeError(f"{command[0]} failed: {done.stderr.strip()[-500:]}")
    return done.stdout


def reachable(patience=15):
    """Whether any of the package stores answers, known within "patience" seconds."""
    answers = queue.Queue()

    def knock(host, port):
        try:
            socket.create_connection((host, port), 5).close()
            answers.put(True)
        except OSError:
            answers.put(False)

    stores = set()
    for uri in output("apt-get", "indextargets", "--format", "$(REPO_URI)").split():
        parts = urlsplit(uri)
        if parts.scheme in ("http", "https"):
            stores.add((parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)))
    # In threads, all at once: looking up a name can take far longer than the connection's own time limit.
    for store in stores:
        threading.Thread(target=knock, args=store, daemon=True).start()
    end = time.monotonic() + patience
    for _ in stores:
        try:
            if answers.get(timeout=max(0, end - time.monotonic())):
                return True
        except queue.Empty:
            break
    return False


def refresh():
    """Refreshes the package lists. Returns None, or why it could not."""
    # Asked first: with Wi-Fi off, apt-get update waits for minutes, until the network is back.
    if not reachable():
        return "internet"
    # Without Error-Mode=any, apt-get update "succeeds" offline and the old lists would pass for new ones.
    done = run("apt-get", "update", "-q", "-o", "APT::Update::Error-Mode=any",
               "-o", "Acquire::http::Timeout=20", "-o", "Acquire::https::Timeout=20")
    if done.returncode == 0:
        return None
    print(done.stderr.strip(), file=sys.stderr)
    if "Could not get lock" in done.stderr:
        return "busy"
    return "failed" if reachable() else "internet"


def waiting_pitop():
    """pi-top's installed packages that have a newer version on offer, also ones apt would hold back."""
    names = [line.split()[1] for line in output("dpkg-query", "-W", "-f=${db:Status-Status} ${Package}\\n").splitlines()
             if line.startswith("installed ") and PITOP.match(line.split()[1])]
    if not names:
        raise RuntimeError("none of pi-top's packages is installed")
    waiting, name, installed = {}, None, None
    for line in output("apt-cache", "policy", *names).splitlines():
        if line and not line.startswith(" "):
            name = line.rstrip(":").split(":")[0]
        elif line.startswith("  Installed: "):
            installed = line.split(": ", 1)[1]
        elif line.startswith("  Candidate: "):
            candidate = line.split(": ", 1)[1]
            if candidate not in (installed, "(none)"):
                waiting[name] = (installed, candidate)
    return waiting


def series(version):
    """"5.82-1.1+rpt3" is in series 5.82. Versions that start with 0 have no series: every new one counts."""
    upstream = re.split(r"[+~]", version.split(":", 1)[-1].rsplit("-", 1)[0])[0]
    numbers = upstream.split(".")
    return upstream if numbers[0] == "0" else ".".join(numbers[:2])


def judge(simulation, pitop):
    """The verdict from apt's dry run and pi-top's waiting versions."""
    wait, look = [], []
    system = 0
    installs = set()
    for action, name, old, new in ACTION.findall(simulation):
        name = name.split(":")[0]
        if action == "Remv":
            (wait if PITOP.match(name) or NEEDED.match(name) else look).append(f"The update would remove {name}")
        elif PITOP.match(name):
            installs.add(name)
            wait.append(f"The update would replace pi-top's {name} ({old} by {new}) and undo changes to it")
        else:
            system += 1
            if FIRMWARE.match(name):
                look.append(f"New firmware: {name} {old} -> {new}")
            elif old and series(old) != series(new):
                if PYTHON.match(name):
                    wait.append(f"A new series of Python: {name} {old} -> {new}")
                elif NEEDED.match(name):
                    look.append(f"A new series of {name}: {old} -> {new}")
    for name, (old, new) in sorted(pitop.items()):
        if name not in installs:
            look.append(f"pi-top has a newer {name} ({old} -> {new}); apt holds it back")
    return {"answer": "WAIT" if wait else "LOOK FIRST" if look else "SAFE",
            "pitop": len(set(pitop) | installs), "os": system, "reasons": wait + look}


def check():
    problem = refresh()
    if problem:
        return {"error": problem}
    simulation = output("apt-get", "-s", "full-upgrade")
    return judge(simulation, waiting_pitop())


def main():
    try:
        answer = check()
    except Exception as e:
        print(e, file=sys.stderr)
        answer = {"error": "failed"}
    if "answer" in answer:
        try:
            with open(REPORT, "w") as f:
                f.write("\n".join([time.strftime("%Y-%m-%d %H:%M"), answer["answer"],
                                   f"Waiting: pi-top {answer['pitop']}, Raspberry Pi OS and others {answer['os']}",
                                   *answer["reasons"]]) + "\n")
        except OSError as e:
            print(e, file=sys.stderr)
    print(json.dumps(answer))


if __name__ == "__main__":
    main()
