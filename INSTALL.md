# Try it yourself

You get pi-top's software **from pi-top**, and our scripts change that copy on your own device. Nothing of pi-top's packages is shared
here. Please do not share the changed packages that you build (see [NOTICE](NOTICE)).

**Experimental.** These steps are written down from the one pi-top [4] we set up. They have not been run from start to end on a clean card,
so expect a bump or two and tell us about it.

## You need

- A pi-top [4] with a Raspberry Pi 4
- A **spare** microSD card. Keep your original one as it is.
- [Raspberry Pi OS Lite (64-bit), Trixie](https://www.raspberrypi.com/software/operating-systems/). In
  [Raspberry Pi Imager](https://www.raspberrypi.com/software/), call the user **`pi`** (some of our files expect it), set up Wi-Fi and turn
  on SSH.

**Start from a freshly written copy.** We only tried a new Lite system, not one that already had other programs or settings, and not the
desktop version.

Type the commands below on the pi-top, over SSH, in order.

## 1. Prepare

Trixie may queue an update of the Raspberry Pi's bootloader on the first start. It is written to the board, so it would affect your original
card too. This stops it from being queued again at later starts, and cancels the one already waiting:

You do not need the update for anything here. We later installed it on our pi-top (November 2026 version) and found nothing broken so far,
but we have not checked the power button or our original card with it.

```bash
sudo systemctl disable --now rpi-eeprom-update
sudo rpi-eeprom-update -r
sudo apt-get update
sudo apt-get install -y git
git clone https://github.com/munecito/pi-top-4-trixie.git ~/pi-top-4-trixie
mkdir -p ~/pitop-work/orig
cp ~/pi-top-4-trixie/trixie/* ~/pitop-work/
```

## 2. Add pi-top's package store

This is pi-top's own store. It only has packages for Bookworm, so we give it a low priority: it must not replace Trixie's packages.

```bash
curl -fsSL https://packagecloud.io/pi-top/pi-top-os/gpgkey | sudo tee /etc/apt/keyrings/pi-top.asc > /dev/null
```

```bash
sudo tee /etc/apt/sources.list.d/pi-top.sources > /dev/null <<'EOF'
Types: deb
URIs: https://packagecloud.io/pi-top/pi-top-os/debian/
Suites: bookworm
Components: main
Signed-By: /etc/apt/keyrings/pi-top.asc
EOF
sudo tee /etc/apt/preferences.d/pi-top > /dev/null <<'EOF'
Package: *
Pin: release o=packagecloud.io/pi-top/pi-top-os
Pin-Priority: 100
EOF
sudo apt-get update
```

## 3. Get pi-top's parts and change them

```bash
cd ~/pitop-work/orig
apt-get download pi-topd pt-miniscreen further-link python3-pitop-{battery,cli,common,core,display,keyboard,miniscreen,pma,system}
bash ~/pitop-work/relax.sh
```

We tested `pi-topd` 5.7.0, `pt-miniscreen` 7.13.0, the Python SDK 0.35.0 and `further-link` 5.11.2. If pi-top has released newer ones, a
script may stop because the line it wants to change is no longer there.

## 4. Install

```bash
cd ~/pitop-work
sudo apt-get install --no-install-recommends ./new/pi-topd_* ./new/python3-pitop-* ./new/pt-miniscreen_*
sudo raspi-config nonint do_i2c 0
```

## 5. Add the helpers for the menu (fan and Bluetooth)

The **EXPERIMENTAL** Bluetooth part is very flaky. You read the warning.

```bash
cd ~/pitop-work
sudo apt-get install --no-install-recommends bluez-alsa-utils libasound2-plugin-bluez
sudo install -m 755 fan-floor.py /usr/local/bin/pitop-fan-floor
sudo install -m 755 pitop-bluetooth.py /usr/local/bin/pitop-bluetooth
sudo install -m 644 pitop-fan-floor@.service pitop-bt-sound.service /etc/systemd/system/
sudo install -D -m 644 bluetooth-audio.conf /etc/systemd/system/bluetooth.service.d/20-audio.conf
sudo install -D -m 644 bluealsa-aplay-buffer.conf /etc/systemd/system/bluealsa-aplay.service.d/buffer.conf
sudo systemctl daemon-reload
sudo systemctl enable pitop-bt-sound
```

## 6. Restart

`pi-topd` adds a line for the small screen to `/boot/firmware/config.txt`, and can remove an empty `[all]` heading at the end while doing
so. Look at the end of the file:

```bash
tail -n 5 /boot/firmware/config.txt
```

If there is no `[all]` line after the last heading such as `[cm5]`, add it, so that lines you add later count for your Pi:

```bash
echo "[all]" | sudo tee -a /boot/firmware/config.txt
```

Then:

```bash
sudo rpi-eeprom-update -r
sudo reboot
```

The small screen should show pi-top's menu.

## Optional: Wi-Fi hotspot

```bash
sudo apt-get install --no-install-recommends wifi-ap-sta
sudo python3 ~/pitop-work/wifi-ap-fix.py ""
sudo reboot
```

The hotspot gets a random password, kept in `/etc/default/wifi-ap-sta`. You can switch the hotspot off from the menu.

## Optional: Further

**Further has no password:** whoever reaches port 8028 on your pi-top can run programs on it. Our setting stops those programs from using
`sudo`, but only use it on a network you trust, and switch it off afterwards. Put the setting in place **before** installing:

```bash
cd ~/pitop-work
sudo install -D -m 644 further-safe.conf /etc/systemd/system/further-link.service.d/safe.conf
sudo apt-get install --no-install-recommends ./new/further-link_*
sudo systemctl disable --now further-link pt-web-vnc-desktop
```

Switch it on from the menu when you want it. It then also starts with the pi-top until you switch it off.
