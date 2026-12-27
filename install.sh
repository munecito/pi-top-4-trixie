#!/bin/bash
# Patches pi-top's packages, which you download from pi-top first (see INSTALL.md), installs them and adds our menu helpers.
# Run as your normal user: bash install.sh
# It does not install the optional Wi-Fi hotspot or Further.
set -euo pipefail

stop() { echo "Stopped: $*" >&2; exit 1; }

here=$(cd "$(dirname "$0")" && pwd)
work=$HOME/pitop-work

[ "$(id -u)" -ne 0 ] || stop "run it without sudo; it asks for sudo itself."
[ "$(id -un)" = pi ] || stop "some files expect the user to be called 'pi'."
grep -q '^VERSION_CODENAME=trixie$' /etc/os-release || stop "this is for Raspberry Pi OS Trixie."
[ "$(dpkg --print-architecture)" = arm64 ] || stop "this is for the 64-bit system."
for p in pi-topd pt-miniscreen further-link python3-pitop-{battery,cli,common,core,display,keyboard,miniscreen,pma,system}; do
  compgen -G "$work/orig/${p}_*.deb" > /dev/null || stop "$p is not in $work/orig. Do the download step in INSTALL.md first."
done

for p in pi-topd pt-miniscreen further-link python3-pitop-{battery,cli,common,core,display,keyboard,miniscreen,pma,system}; do
  files=("$work/orig/${p}"_*.deb)
  [ ${#files[@]} -eq 1 ] || stop "there are ${#files[@]} versions of $p in $work/orig. Delete the old ones and run this again."
done

echo "== Getting what our scripts need"
sudo apt-get update
sudo apt-get install -y --no-install-recommends python3-pil  # a fresh Lite system lacks it; menu-bluetooth-page.py draws an icon

echo "== Changing your copy of pi-top's packages"
cp "$here"/trixie/* "$work/"
bash "$work/relax.sh"

echo "== Installing"
cd "$work"
sudo apt-get install -y --reinstall --no-install-recommends \
  ./new/pi-topd_*.deb ./new/python3-pitop-*.deb ./new/pt-miniscreen_*.deb bluez-alsa-utils libasound2-plugin-bluez
sudo raspi-config nonint do_i2c 0

echo "== Adding the fan, Bluetooth and Wi-Fi helpers"
sudo install -m 755 fan-floor.py /usr/local/bin/pitop-fan-floor
sudo install -m 755 pitop-bluetooth.py /usr/local/bin/pitop-bluetooth
sudo install -m 755 pitop-wifi.py /usr/local/bin/pitop-wifi
sudo install -m 755 pitop-tailscale.py /usr/local/bin/pitop-tailscale  # for the menu page; Tailscale itself is optional
sudo install -m 755 pitop-update-check.py /usr/local/bin/pitop-update-check
sudo install -m 644 pitop-fan-floor@.service pitop-bt-sound.service /etc/systemd/system/
sudo install -D -m 644 bluetooth-audio.conf /etc/systemd/system/bluetooth.service.d/20-audio.conf
sudo install -D -m 644 bluealsa-aplay-buffer.conf /etc/systemd/system/bluealsa-aplay.service.d/buffer.conf
sudo systemctl daemon-reload
sudo systemctl enable pitop-bt-sound

echo
echo "Done. Restart with: sudo reboot"
echo "The small screen should then show pi-top's menu."
