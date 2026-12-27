#!/usr/bin/python3
# Bluetooth actions for the menu's "Devices" page. Install as /usr/local/bin/pitop-bluetooth. Runs as root.
#   phone-window   lets a phone find and pair with the pi-top for 3 minutes (only phones are trusted and stay paired)
#   scan           lists saved and new headphones, speakers, mice and keyboards that are not connected; prints JSON
#   pair ADDRESS   connects one of them, pairing and trusting it first if it is new
#   forget         removes all pairings
#   output         prints "speaker" or "earphones"; "output toggle" changes it
#   volume         prints the earphones' or speaker's volume; "volume up" or "volume down" changes it by 10 %
#   watch          keeps a phone and earphones from being connected together (the last one wins), and while the output is "earphones" and they are connected, makes them ALSA's default (see pitop-bt-sound.service)
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from contextlib import contextmanager

SINK = "0000110b-0000-1000-8000-00805f9b34fb"  # Audio Sink: the device can play sound
SOURCE = "0000110a-0000-1000-8000-00805f9b34fb"  # Audio Source: the wrong direction for earphones
OUTPUT_FILE = "/etc/pitop-bt-output"
ASOUND = "/etc/asound.conf"
MARK = "# written by pitop-bluetooth"
PHONE_SECONDS = 180
LOCK = "/run/pitop-bluetooth.lock"
SOUND_TRIES = 3  # per connection


def run(*command, timeout=30):
    try:
        return subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        return ""


def info(address):
    return run("bluetoothctl", "info", address)


def devices(*kind):
    lines = run("bluetoothctl", "devices", *kind).splitlines()
    return [line.split(" ", 2)[1] for line in lines if line.startswith("Device ")]


def field(text, name):
    for line in text.splitlines():
        if line.strip().startswith(name + ":"):
            return line.split(":", 1)[1].strip()
    return ""


@contextmanager
def locked():
    """The menu and "watch" both switch the sound: one at a time."""
    with open(LOCK, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def wait_for(check, seconds, meanwhile=lambda: time.sleep(1)):
    """Until check() is true, at most about this long."""
    end = time.time() + seconds
    while not check() and time.time() < end:
        meanwhile()


def session(out=subprocess.DEVNULL):
    """A bluetoothctl that stays open, with an agent that asks no questions."""
    ctl = subprocess.Popen(["bluetoothctl"], stdin=subprocess.PIPE, stdout=out, text=True)

    def send(command, wait=1):
        ctl.stdin.write(command + "\n")
        ctl.stdin.flush()
        time.sleep(wait)

    time.sleep(2)
    for command in ("agent off", "agent NoInputNoOutput", "default-agent"):
        send(command)
    return ctl, send


def power_on():
    run("/usr/sbin/rfkill", "unblock", "bluetooth")
    run("bluetoothctl", "power", "on")


def phone_window():
    power_on()
    # A phone that has forgotten the pi-top cannot pair again while the pi-top still remembers it: drop old phone entries.
    for address in devices("Paired"):
        text = info(address)
        if field(text, "Icon") == "phone" and field(text, "Connected") != "yes":
            run("bluetoothctl", "remove", address)
    before = set(devices("Paired"))
    ctl, send = session(out=None)  # its messages go to the log: journalctl -u pitop-bt-phone
    send("pairable on")
    send(f"discoverable-timeout {PHONE_SECONDS}")
    send("discoverable on")
    end = time.time() + PHONE_SECONDS
    while time.time() < end:
        send("yes", 2)  # answers "Authorize service"; does nothing when nothing is asked
        for address in devices("Paired"):
            if field(info(address), "Icon") == "phone":  # trust lets a device connect by itself from then on
                run("bluetoothctl", "trust", address)
    send("discoverable off")
    send("quit")
    ctl.wait(timeout=10)
    for address in devices("Paired"):  # anything else that paired meanwhile does not stay
        text = info(address)
        if address not in before and field(text, "Icon") != "phone" and field(text, "Trusted") != "yes":
            run("bluetoothctl", "remove", address)


def scan():
    power_on()
    # Two searches: a short mixed one missed earphones that were ready to pair.
    run("bluetoothctl", "--timeout", "15", "scan", "bredr")  # earphones, speakers, older mice
    run("bluetoothctl", "--timeout", "8", "scan", "le")  # newer mice and keyboards
    paired, connected = devices("Paired"), set(devices("Connected"))
    found = []
    # Saved ones first, so they can be connected again, then new ones.
    for address in paired + [a for a in devices() if a not in paired]:
        text = info(address)
        if address not in connected and field(text, "Icon").startswith(("audio", "input")) and field(text, "Name"):
            found.append({"address": address, "name": field(text, "Name")})
    print(json.dumps(found))


def connect_sound(address):
    """Some earphones offer both directions, and a plain connect may pick the wrong one: ask for playback."""
    path = "/org/bluez/hci0/dev_" + address.replace(":", "_")
    run("busctl", "call", "org.bluez", path, "org.bluez.Device1", "DisconnectProfile", "s", SOURCE)
    time.sleep(2)
    run("busctl", "call", "org.bluez", path, "org.bluez.Device1", "ConnectProfile", "s", SINK)


def pair(address):
    """Connects a saved device, or pairs and connects a new one."""
    power_on()
    text = info(address)
    if field(text, "Icon").startswith("audio"):  # a phone and earphones do not work together: the phone goes first
        for other in devices("Connected"):
            if field(info(other), "Icon") == "phone":
                run("bluetoothctl", "disconnect", other)
    if field(text, "Paired") == "yes":
        if SINK in text:
            connect_sound(address)  # one request: a plain connect first gets in its way
        else:
            run("bluetoothctl", "connect", address)
        if field(info(address), "Connected") != "yes":
            sys.exit("could not connect")
        return
    ctl, send = session()
    send("scan on")
    wait_for(lambda: address in devices(), 15)
    send(f"pair {address}")
    wait_for(lambda: field(info(address), "Paired") == "yes", 20, lambda: send("yes", 2))  # "yes" answers any question
    send("yes")
    send(f"trust {address}")
    send("scan off")
    send("quit")
    ctl.wait(timeout=10)
    text = info(address)
    if field(text, "Paired") != "yes":
        sys.exit("pairing failed")
    if SINK in text:
        connect_sound(address)
    else:
        run("bluetoothctl", "connect", address)


def forget():
    for address in devices("Paired"):
        run("bluetoothctl", "remove", address)
    write_default(None)


def output():
    try:
        with open(OUTPUT_FILE) as f:
            return "earphones" if f.read().strip() == "earphones" else "speaker"
    except FileNotFoundError:
        return "speaker"


def restart_phone_music():
    """Phone music already playing stays on the old output until its player starts again."""
    run("systemctl", "try-restart", "bluealsa-aplay")


def write_default(address):
    """Makes the earphones ALSA's default, or with None gives the speaker back. Leaves other people's asound.conf alone."""
    try:
        with open(ASOUND) as f:
            old = f.read()
    except FileNotFoundError:
        old = None
    if old is not None and not old.startswith(MARK):
        return
    if address is None:
        if old is not None:
            os.remove(ASOUND)
            restart_phone_music()
        return
    new = (f"{MARK}\npcm.!default {{\n    type plug\n    slave.pcm {{\n        type bluealsa\n"
           f'        device "{address}"\n        profile "a2dp"\n    }}\n}}\n')
    if new != old:
        with open(ASOUND, "w") as f:
            f.write(new)
        restart_phone_music()


def earphones(tries):
    """The address of connected earphones that are ready to play, or None. "tries" counts the attempts to make them ready."""
    connected = devices("Connected")
    for address in set(tries) - set(connected):
        del tries[address]
    for address in connected:
        if SINK not in info(address):
            continue
        ready = f"dev_{address.replace(':', '_')}/a2dpsrc/sink"
        if ready not in run("bluealsa-cli", "list-pcms") and tries.get(address, 0) < SOUND_TRIES:
            tries[address] = tries.get(address, 0) + 1
            connect_sound(address)
            time.sleep(2)
        if ready in run("bluealsa-cli", "list-pcms"):
            tries.pop(address, None)
            return address
    return None


def volume(change=None):
    """The earphones' or speaker's volume in percent, after a step "up" or "down" if asked; "none" without one."""
    for pcm in run("bluealsa-cli", "list-pcms").split():
        if not pcm.endswith("/a2dpsrc/sink"):
            continue
        levels = [int(n) for n in re.findall(r"\d+", field(run("bluealsa-cli", "info", pcm), "Volume"))]
        if not levels:
            break
        percent = round(max(levels) * 10 / 127) * 10
        if change:
            percent = min(100, max(0, percent + (10 if change == "up" else -10)))
            run("bluealsa-cli", "volume", pcm, *[str(round(percent * 127 / 100))] * len(levels))
        return f"{percent}%"
    return "none"


def one_at_a_time(before):
    """A phone and earphones together break up the sound (one radio), so the one connected last wins. Returns both groups."""
    phones, players = set(), set()
    for address in devices("Connected"):
        text = info(address)
        if field(text, "Icon") == "phone":
            phones.add(address)
        elif SINK in text:
            players.add(address)
    drop = set()
    if before is not None:
        if phones - before[0]:
            drop = players
        elif players - before[1]:
            drop = phones
    for address in drop:
        run("bluetoothctl", "disconnect", address)
    return phones - drop, players - drop


def watch():
    connected, tries = None, {}
    while True:
        with locked():
            connected = one_at_a_time(connected)
            write_default(earphones(tries) if output() == "earphones" else None)
        time.sleep(3 if any(connected) else 8)  # less often while nothing is connected


def main():
    command, rest = sys.argv[1], sys.argv[2:]
    if command == "phone-window":
        phone_window()
    elif command == "scan":
        scan()
    elif command == "pair":
        with locked():
            pair(rest[0])
    elif command == "forget":
        with locked():
            forget()
    elif command == "output":
        if rest == ["toggle"]:
            with locked():
                new = "speaker" if output() == "earphones" else "earphones"
                with open(OUTPUT_FILE, "w") as f:
                    f.write(new + "\n")
                write_default(earphones({}) if new == "earphones" else None)
        print(output())
    elif command == "volume":
        print(volume(*rest))
    elif command == "watch":
        watch()
    else:
        sys.exit("unknown command")


if __name__ == "__main__":
    main()
