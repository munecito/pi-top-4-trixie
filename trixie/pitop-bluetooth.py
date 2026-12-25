#!/usr/bin/python3
# Bluetooth actions for the menu's "Devices" page. Install as /usr/local/bin/pitop-bluetooth. Runs as root.
#   phone-window   lets a phone find and pair with the pi-top for 3 minutes (accepts any device meanwhile)
#   scan           lists saved and new headphones, speakers, mice and keyboards that are not connected; prints JSON
#   pair ADDRESS   connects one of them, pairing and trusting it first if it is new
#   forget         removes all pairings
#   output         prints "speaker" or "earphones"; "output toggle" changes it
#   volume         prints the earphones' or speaker's volume; "volume up" or "volume down" changes it by 10 %
#   watch          keeps a phone and earphones from being connected together (the last one wins), and while the output is "earphones" and they are connected, makes them ALSA's default (see pitop-bt-sound.service)
import json
import os
import re
import subprocess
import sys
import time

SINK = "0000110b-0000-1000-8000-00805f9b34fb"  # Audio Sink: the device can play sound
SOURCE = "0000110a-0000-1000-8000-00805f9b34fb"  # Audio Source: the wrong direction for earphones
OUTPUT_FILE = "/etc/pitop-bt-output"
ASOUND = "/etc/asound.conf"
MARK = "# written by pitop-bluetooth"
PHONE_SECONDS = 180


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
    ctl, send = session(out=None)  # its messages go to the log: journalctl -u pitop-bt-phone
    send("pairable on")
    send(f"discoverable-timeout {PHONE_SECONDS}")
    send("discoverable on")
    end = time.time() + PHONE_SECONDS
    while time.time() < end:
        send("yes", 2)  # answers "Authorize service"; does nothing when nothing is asked
        for address in devices("Paired"):
            run("bluetoothctl", "trust", address)
    send("discoverable off")
    send("quit")
    ctl.wait(timeout=10)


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
    send("scan on", 6)
    send(f"pair {address}", 8)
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


def earphones():
    """The address of connected earphones that are ready to play, or None."""
    for address in devices("Connected"):
        if SINK not in info(address):
            continue
        ready = f"dev_{address.replace(':', '_')}/a2dpsrc/sink"
        if ready not in run("bluealsa-cli", "list-pcms"):
            connect_sound(address)
            time.sleep(2)
        if ready in run("bluealsa-cli", "list-pcms"):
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
    connected = None
    while True:
        connected = one_at_a_time(connected)
        write_default(earphones() if output() == "earphones" else None)
        time.sleep(3)


def main():
    command, rest = sys.argv[1], sys.argv[2:]
    if command == "phone-window":
        phone_window()
    elif command == "scan":
        scan()
    elif command == "pair":
        pair(rest[0])
    elif command == "forget":
        forget()
    elif command == "output":
        if rest == ["toggle"]:
            new = "speaker" if output() == "earphones" else "earphones"
            with open(OUTPUT_FILE, "w") as f:
                f.write(new + "\n")
            write_default(earphones() if new == "earphones" else None)
        print(output())
    elif command == "volume":
        print(volume(*rest))
    elif command == "watch":
        watch()
    else:
        sys.exit("unknown command")


main()
