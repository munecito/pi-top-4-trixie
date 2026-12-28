# Try it yourself

You get pi-top's software **from pi-top**, and our scripts change that copy on your own device. Nothing of pi-top's packages is shared
here. Please do not share the changed packages that you build (see [NOTICE](NOTICE)).

**Experimental.** We ran steps 1 to 5 once on a freshly written card, on the one pi-top [4] we have, and it worked after one fix to the
installer. The optional parts were not part of that run. Expect a bump or two and tell us about it.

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

```bash
sudo apt-get update
sudo apt-get install -y git
git clone https://github.com/munecito/pi-top-4-trixie.git ~/pi-top-4-trixie
mkdir -p ~/pitop-work/orig
```

## 2. Add pi-top's package store

This is pi-top's own store. It only has packages for Bookworm, so we give it a very low priority: apt must not replace Trixie's packages
with its ones, and below 100 it also does not replace our changed copies with newer versions.

If you set it up earlier with priority 100, change the number to 50:
`sudo sed -i 's/^Pin-Priority: 100$/Pin-Priority: 50/' /etc/apt/preferences.d/pi-top`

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
Pin-Priority: 50
EOF
sudo apt-get update
```

## 3. Get pi-top's parts

```bash
cd ~/pitop-work/orig
apt-get download {pi-topd,pt-miniscreen,further-link,python3-pitop-{battery,cli,common,core,display,keyboard,miniscreen,pma,system}}/bookworm
```

`/bookworm` asks for pi-top's newest version also when our changed copy is already installed. If you download again later, empty
`~/pitop-work/orig` first: the installer stops when it finds two versions of a package.

## 4. Run our installer

It downloads a lot, so give it several minutes.

```bash
bash ~/pi-top-4-trixie/install.sh
```

[The script](install.sh) changes your copy of pi-top's packages, installs them and adds the fan, Bluetooth and Wi-Fi helpers. Read it first if you
like. The **EXPERIMENTAL** section of the menu is our own addition, not pi-top's, and its Bluetooth part is very flaky. You
read the warning.

We tested `pi-topd` 5.7.0, `pt-miniscreen` 7.13.0, the Python SDK 0.35.0 and `further-link` 5.11.2. If pi-top has released newer ones, the
installer may stop because the line it wants to change is no longer there.

## 5. Restart

```bash
sudo reboot
```

The small screen should show pi-top's menu.

## Joining another Wi-Fi network

**Experimental, and not a pi-top feature.** In the menu, go to **EXPERIMENTAL**, read past the warnings, then **Join network**. Up and down choose (hold to go faster), O accepts, X goes back or deletes
the last character. A saved network offers **Join** or **Forget**; the one in use cannot be forgotten. The password stays visible while you type. If joining fails, the pi-top goes back to the network it was on. It does not
cover hidden networks or ones that ask for a user name.

With the hotspot installed, it is switched off while a network is joined and on again afterwards. On a network with a sign-in page
(hotel, café) the screen then shows the hotspot's name and password: connect a phone or computer to it, open `neverssl.com` and sign
in. The screen says **Signed in** when the pi-top is online. To get the screen again, choose the connected network in the list.
Switch **Cloudflare DNS** and Tailscale off first, or the sign-in page may not appear. To see whether there is a sign-in page, the
pi-top fetches a small test page from `nmcheck.gnome.org`. **The sign-in part has not been tried at a real sign-in page yet,**
only with a pretend one, where it worked from start to end with a phone.

If the small screen shows an address but nothing can reach the pi-top, switch Wi-Fi off and on in the menu. This happened twice here, once right
after the hotspot was switched off; the cause is not known.

## Checking for updates

**Experimental, and not a pi-top feature.** In the menu, go to **EXPERIMENTAL**, then **Check update**, and press O. It needs the internet
and takes from a few seconds to a few minutes. It refreshes the list of packages and does a dry run: **it installs nothing**. It shows how
many updates are waiting for pi-top's software and for Raspberry Pi OS (other package stores count there too), the time, and one of:

- **SAFE:** nothing we know of speaks against updating. It is not a promise: keep a copy of your card.
- **LOOK FIRST:** a part that our fixes stand on would move to a new series, something would be removed, pi-top has a newer version
  that apt holds back, or firmware (`raspi-firmware`, `rpi-eeprom`, `firmware-brcm80211`) would be updated. A bootloader update is written to the board,
  so putting the old card back does not undo it.
- **WAIT:** updating would replace one of pi-top's changed packages, remove a part we need, or move to a new series of Python.

The reasons are in `/var/log/pitop-update-check.txt`. The check can also be run by hand:

```bash
sudo pitop-update-check
```

**Already installed an earlier version of this project?** Add only this item:

```bash
cd ~/pi-top-4-trixie && git pull
sudo install -m 755 trixie/pitop-update-check.py /usr/local/bin/pitop-update-check
sudo python3 trixie/menu-update-check-page.py "" && sudo systemctl restart pt-miniscreen
```

## Optional: Tailscale

**Experimental menu page; Tailscale itself is not ours or pi-top's.** [Tailscale](https://tailscale.com/) lets you reach your pi-top from
anywhere, through your own account. Install it from Tailscale's own package store (these are the Debian Trixie commands from
[their download page](https://pkgs.tailscale.com/stable/)), plus one small package that draws the QR code:

```bash
sudo mkdir -p --mode=0755 /usr/share/keyrings
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.noarmor.gpg | sudo tee /usr/share/keyrings/tailscale-archive-keyring.gpg > /dev/null
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.tailscale-keyring.list | sudo tee /etc/apt/sources.list.d/tailscale.list
sudo apt-get update && sudo apt-get install -y tailscale python3-qrcode
```

Then, on the small screen: **EXPERIMENTAL** → **Tailscale** → **Sign in**, scan the code with your phone and sign in to **your** account.
The same page switches Tailscale off and on, and signs out.

- Tailscale asks you to sign in again after some months (180 days unless you chose otherwise). To stop that for this pi-top, open
  [your machines](https://login.tailscale.com/admin/machines) and choose **Disable key expiry** for it.
- Whatever your Tailscale access rules let through can reach the pi-top's SSH, and Further while it is switched on (it has no password).
- If your Tailscale network has its own DNS servers that override local ones, they are used instead of the menu's **Cloudflare DNS** while
  Tailscale is on, even though the menu shows Cloudflare as on.
- Anyone who can press the buttons can sign it out, or sign it in to their own account. **Sign out before you give the pi-top away.**

## Optional: Wi-Fi hotspot

```bash
sudo apt-get install --no-install-recommends wifi-ap-sta
sudo python3 ~/pitop-work/wifi-ap-fix.py ""
sudo reboot
```

The hotspot gets a random password, kept in `/etc/default/wifi-ap-sta`. You can switch the hotspot off from the menu.

## Optional: Further

**Further has no password:** whoever reaches port 8028 can run programs on your pi-top. Our setting runs them as a user of their own,
`further`, which has no `sudo` and cannot read your home folder (your SSH keys), the boot partition, mounted drives or the hotspot
password. They can still use the pi-top's parts (screen, buttons, GPIO) and your network, and read what any user can. Use Further only
on a network you trust, and switch it off afterwards. Projects sent from Further are kept in `/var/lib/further-link`, so they do not
show in the menu's **Projects**. Put the setting in place **before** installing (if you set up Further earlier, run these again):

```bash
cd ~/pitop-work
sudo useradd --system --user-group --home-dir /var/lib/further-link --shell /bin/bash --groups gpio,i2c,spi,video,render,audio,dialout further
sudo install -D -m 644 further-safe.conf /etc/systemd/system/further-link.service.d/safe.conf
sudo apt-get install --no-install-recommends ./new/further-link_*
sudo systemctl daemon-reload
sudo systemctl disable --now further-link pt-web-vnc-desktop
```

Switch it on from the menu when you want it. It then also starts with the pi-top until you switch it off.
