#!/usr/bin/python3
# Joins Wi-Fi networks for the menu's "Join network" page. Install as /usr/local/bin/pitop-wifi. Runs as root. Prints JSON.
#   scan       lists the networks in reach, strongest first, then the saved ones out of reach (without a signal). Leaves out hidden
#              ones and those that need a user name or use WEP.
#   join HEX   joins the network whose name is HEX (the name's bytes as hex digits, from "scan"). A password is read from standard
#              input, never from the command line; without one it uses the saved network, or joins an open one.
#              If it fails, the network that was connected before comes back.
#   forget HEX removes a saved network, but not the connected one.
import fcntl
import json
import os
import signal
import subprocess
import sys
import uuid

DEVICE = "wlan0"
FOLDER = "/etc/NetworkManager/system-connections/"
JOIN_SECONDS = 60
LOCK = "/run/pitop-wifi.lock"


def nmcli(*command, timeout=30):
    try:
        return subprocess.run(["/usr/bin/nmcli", *command], capture_output=True, text=True, errors="replace",
                              timeout=timeout, env={**os.environ, "LC_ALL": "C.UTF-8"})
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, 1, "", "timeout")


def value(*command):
    return nmcli("-g", *command).stdout.strip()


def wifi_is_on():
    return nmcli("radio", "wifi").stdout.strip() == "enabled"


def hotspot_is_on():
    """The radio serves the hotspot and the normal Wi-Fi only on one channel, so another network cannot be joined meanwhile."""
    for line in value("DEVICE,TYPE,STATE,CON-UUID", "device").splitlines():
        fields = line.split(":")
        if len(fields) == 4 and fields[0] != DEVICE and fields[1:3] == ["wifi", "connected"]:
            # A second adapter that only joins a network is not a hotspot.
            if value("802-11-wireless.mode", "connection", "show", fields[3]) == "ap":
                return True
    return False


def active():
    """The UUID of the connected network, or an empty text."""
    return value("GENERAL.CON-UUID", "device", "show", DEVICE)


def saved():
    """The saved networks: UUID and name as bytes."""
    found = {}
    for line in value("UUID,TYPE", "connection", "show").splitlines():
        number, kind = line.split(":", 1)
        if kind != "802-11-wireless" or value("802-11-wireless.mode", "connection", "show", number) == "ap":
            continue
        name = nmcli("-e", "no", "-g", "802-11-wireless.ssid", "connection", "show", number).stdout
        found[number] = name.removesuffix("\n").encode()
    return found


def security(wpa, rsn, words):
    """Which kind of password a network needs: "open", "psk", "sae" (WPA3 only), or None if we cannot join it."""
    flags = (wpa + " " + rsn).split()
    if "psk" in flags:
        return "psk"
    if "sae" in flags:
        return "sae"
    return "open" if words in ("", "--") else None


def networks():
    done = nmcli("-g", "SSID-HEX,SIGNAL,WPA-FLAGS,RSN-FLAGS,SECURITY", "device", "wifi", "list", "ifname", DEVICE, "--rescan", "yes")
    if done.returncode != 0:  # not to be taken for "no networks"
        raise RuntimeError(f"nmcli could not list the networks: {done.stderr.strip()}")
    found = {}
    for line in done.stdout.strip().splitlines():
        code, signal_strength, wpa, rsn, words = line.split(":")
        kind = security(wpa, rsn, words)
        if not bytes.fromhex(code).strip(b"\0") or kind is None:
            continue
        if code not in found or int(signal_strength) > found[code]["signal"]:
            found[code] = {"id": code, "name": printable(bytes.fromhex(code)), "signal": int(signal_strength),
                           "kind": kind}
    return sorted(found.values(), key=lambda n: -n["signal"])


def scan():
    if not wifi_is_on():
        return {"error": "off"}
    known, now = saved(), active()
    found = networks()
    for n in found:
        numbers = [number for number, name in known.items() if name == bytes.fromhex(n["id"])]
        n["saved"], n["connected"] = bool(numbers), now in numbers
    for name in sorted(set(known.values()) - {bytes.fromhex(n["id"]) for n in found}):
        found.append({"id": name.hex().upper(), "name": printable(name), "signal": None, "kind": None, "saved": True,
                      "connected": known.get(now) == name})
    return {"networks": found}


def escape(text):
    return text.replace("\\", "\\\\").replace(" ", "\\s").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def printable(name):
    """The name for the screen."""
    return "".join(c if c.isprintable() else "?" for c in name.decode(errors="replace"))


def profile_path(number):
    return f"{FOLDER}pitop-{number}.nmconnection"


def write_profile(number, name, kind, password, autoconnect):
    """Writes the network's file, readable only by root, and has NetworkManager read it."""
    # Nothing of the network's name goes into the file as text: a name with a line break would add lines of its own.
    text = (f"[connection]\nid=pitop-{number}\nuuid={number}\ntype=wifi\ninterface-name={DEVICE}\n"
            f"autoconnect={'true' if autoconnect else 'false'}\n\n"
            f"[wifi]\nmode=infrastructure\nssid={''.join(f'{b};' for b in name)}\n\n")
    if kind != "open":
        text += f"[wifi-security]\nkey-mgmt={'sae' if kind == 'sae' else 'wpa-psk'}\npsk={escape(password)}\n\n"
    text += "[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n"
    path = profile_path(number)
    with open(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(text)
    os.replace(path + ".new", path)
    return nmcli("connection", "load", path).returncode == 0


def connect(number):
    """Connects a saved network. Returns None if it worked, otherwise the reason."""
    result = nmcli("--wait", str(JOIN_SECONDS), "connection", "up", "uuid", number, "ifname", DEVICE, timeout=JOIN_SECONDS + 10)
    if result.returncode == 0:
        return None
    message = result.stderr.lower()
    for words, reason in (("secrets were required", "password"), ("could not be found", "gone"), ("ip configuration", "address")):
        if words in message:
            return reason
    return "failed"


def join(code, password):
    name = bytes.fromhex(code)
    if not wifi_is_on():
        return {"error": "off"}
    if hotspot_is_on():
        return {"error": "hotspot"}
    before = active()
    old = [number for number, ssid in saved().items() if ssid == name]
    new = None
    reason = "failed"
    try:
        if old and not password:
            reason = connect(before if before in old else old[0])
        else:
            kind = next((n["kind"] for n in networks() if n["id"] == code), None)
            if kind is None:
                reason = "gone"
            elif kind != "open" and not password:
                reason = "password"
            else:
                new = str(uuid.uuid4())
                # It connects by itself only once it has worked, so a wrong password leaves nothing behind.
                reason = connect(new) if write_profile(new, name, kind, password, False) else "failed"
                if reason is None:
                    write_profile(new, name, kind, password, True)
                    for number in old:  # the same network with its earlier password
                        nmcli("connection", "delete", "uuid", number)
    finally:
        if reason is not None:
            if new:
                nmcli("connection", "delete", "uuid", new)
                for path in (profile_path(new), profile_path(new) + ".new"):  # a file NetworkManager refused still has the password
                    if os.path.exists(path):
                        os.remove(path)
            if before and active() != before:
                connect(before)
    if reason is None:
        return {"address": value("IP4.ADDRESS", "device", "show", DEVICE).split("/")[0]}
    return {"error": reason, "back": bool(before) and active() == before}


def forget(code):
    numbers = [number for number, name in saved().items() if name == bytes.fromhex(code)]
    if active() in numbers:
        return {"error": "connected"}
    results = [nmcli("connection", "delete", "uuid", number).returncode for number in numbers]
    return {"error": "failed"} if any(results) else {"forgotten": len(numbers)}


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))  # so that "finally" above still runs
    command, rest = sys.argv[1], sys.argv[2:]
    # One change at a time: during a join the earlier network is not "connected", and forgetting it would leave no way back.
    lock = open(LOCK, "w")
    if command in ("join", "forget"):
        fcntl.flock(lock, fcntl.LOCK_EX)
    if command == "scan":
        action = scan
    elif command == "join":
        password = "" if sys.stdin.isatty() else sys.stdin.readline().removesuffix("\n")
        action = lambda: join(rest[0], password)
    elif command == "forget":
        action = lambda: forget(rest[0])
    else:
        sys.exit("unknown command")
    try:
        answer = action()
    except RuntimeError as e:
        print(e, file=sys.stderr)
        answer = {"error": "failed"}
    print(json.dumps(answer))


if __name__ == "__main__":
    main()
