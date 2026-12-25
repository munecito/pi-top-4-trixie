#!/usr/bin/python3
# What the menu's Tailscale page needs, answered in JSON. Install as /usr/local/bin/pitop-tailscale; run as root.
#   status | login [new] | on | off | logout
import json
import shutil
import subprocess
import sys
import time


def tailscale(*arguments, timeout=30):
    return subprocess.run(["tailscale", *arguments], capture_output=True, text=True, timeout=timeout)


def status():
    info = json.loads(tailscale("status", "--json", timeout=10).stdout)
    state = {"Running": "on", "Stopped": "off", "NeedsLogin": "signedout", "NeedsMachineAuth": "approve"}.get(
        info.get("BackendState"), "starting")
    user = (info.get("User") or {}).get(str((info.get("Self") or {}).get("UserID")), {})
    address = next((a for a in info.get("TailscaleIPs") or [] if "." in a), "")
    return {"state": state, "url": info.get("AuthURL") or "", "account": user.get("LoginName", ""), "address": address}


def login(new):
    now = status()
    if now["state"] != "signedout":
        return now
    if new and now["url"]:
        tailscale("logout")  # forgets the sign-in that was started, so that the next one has a new code
        now = status()
    if now["url"]:
        return now
    # A bare "up" keeps the settings made by hand. It waits for the sign-in, so it runs on its own for 10 minutes.
    subprocess.Popen(["timeout", "600", "tailscale", "up"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(40):
        time.sleep(0.5)
        now = status()
        if now["url"] or now["state"] not in ("signedout", "starting"):
            return now
    return {"error": "internet"}


def change(*arguments):
    done = tailscale(*arguments)
    return status() if done.returncode == 0 else {"error": "failed"}


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command not in ("status", "login", "on", "off", "logout"):
        sys.exit("use: pitop-tailscale status | login [new] | on | off | logout")
    if not shutil.which("tailscale"):
        return {"state": "missing", "url": ""}
    try:
        if command == "status":
            return status()
        if command == "login":
            return login(sys.argv[2:] == ["new"])
        return change(*{"on": ["up"], "off": ["down"], "logout": ["logout"]}[command])
    except (subprocess.TimeoutExpired, ValueError):
        return {"error": "failed"}


print(json.dumps(main()))
