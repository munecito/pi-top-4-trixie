# Technical notes: pi-top [4] on Trixie

State on 28 December 2026. Goal: the pi-top [4] fully working on Raspberry Pi OS Trixie, 64-bit Lite.

## Decisions

1. **Trixie.** pi-top has no packages for Trixie, so its software has to be made to work. The fallback is pi-topOS for Bookworm
   (https://pi-top.com/products/os/).
2. **Use a spare card.** The original card is the way back: do not change it.
3. **Raspberry Pi OS Lite, not the desktop version and not plain Debian.** Fewer programs make problems easier to find, and the desktop can be
   added later (`rpd-wayland-core` and related packages). `pi-topd` depends on `raspi-config`.

## State

Tested on one pi-top [4] with a Raspberry Pi 4 (8 GB), Raspberry Pi OS Trixie Lite 64-bit (image 2026-12-24, kernel 6.18.65),
`pi-topd` 5.7.0 and the Python SDK 0.35.0.

**Works** (tried on the device): the small screen and the four buttons; battery level and charging state; restart; the built-in speaker; the fan;
the power button; pi-top's menu with Hello, Pong, Cloudflare DNS, SSH, the System (temperature too) and Network pages, the Wi-Fi hotspot and the Bluetooth
on/off item. LED Flashing and Distance start and stop without the kit's parts.

**Experimental:** Bluetooth headphones, phone and mouse; joining a Wi-Fi network from the small screen; Tailscale.

**Not done or not tested:**

- Kit demos need the kit's parts. Robotics needs `python3-pitop` with relaxed version limits (flask, flask-cors, gevent, numpy).
  `python3-dlib` and `python3-imutils` come only from pi-top; check that they work with Python 3.13.
- VNC needs a desktop and a VNC server (the switch expects `vncserver-x11-serviced`). Not tried.
- Further: connecting from pi-top's website.
- The Fan item's steps up when hot.

## pi-top's software on Trixie

- pi-top's Bookworm store is added at priority 50, so it replaces neither Trixie's packages nor our changed copies (the test device still
  has 100): `/etc/apt/sources.list.d/pi-top.sources`,
  `/etc/apt/preferences.d/pi-top`, key in `/etc/apt/keyrings/pi-top.asc`. The store has no `trixie` ("404 not found").
- The packages refuse to install only because of upper version limits: `python3-pyee` (< 10), `python3-zmq` (< 25), `python3-numpy` (< 2.0).
  `arping` clashes with Trixie's `iputils-arping`, and `python3-rpi.gpio` with `python3-rpi-lgpio`.
- `trixie/relax.sh` makes local copies that accept Trixie's versions (version ends in `+trixie3`) and applies the fixes below. It expects the
  repository's scripts in `~/pitop-work` and pi-top's packages in `~/pitop-work/orig` (`apt-get download`). Install with
  `sudo apt-get install --no-install-recommends ./new/*.deb`. The changed packages are not in this repository.
- Pillow 11 no longer has `textsize()`. `trixie/pillow-fix.py` corrects the small screen package.
- On Trixie only one program can hold a pin, and the menu held the screen's data/command pin (GPIO17) all the time, so no game or other program
  could use the screen ("GPIO not allocated"). `trixie/screen-pin-fix.py` holds it only during each write. Releasing the pin failed once
  ("GPIO busy") and stopped the screensaver's animation; the script now logs that and carries on. The cause is not known.
- Programs that use the screen need a working folder where they can write (`lgpio` makes a small file there).
- `pi-topd` adds `dtoverlay=spi1-1cs` to `config.txt` for the small screen. Its reader dropped the last, empty `[all]` heading when saving, so
  lines added later at the end would count only for a Pi 5. `trixie/config-fix.py` corrects it.
- `pi-top devices` needs a real terminal: use `ssh -t`.
- The built-in speaker is the card `Headphones` (`aplay -D plughw:CARD=Headphones`).
- **The menu's lock file:** if the menu stops with "Permission denied" on `/tmp/.com.pi-top.sdk.miniscreen.lock` (a test run as another user
  made the file), check that no program uses it, delete it, then `sudo systemctl reset-failed pt-miniscreen` and
  `sudo systemctl start pt-miniscreen`.
- Small screen test: with `pitop.miniscreen.Miniscreen`, `display_image()` takes the screen over, and pi-top's menu comes back when the
  program ends.

**Newer releases on GitHub (seen 27 December 2026).** pi-top's Bookworm store had `pt-miniscreen` 7.13.0-1 and `pi-topd` 5.7.0-2, while
GitHub had released [pt-miniscreen 7.14.0-1](https://github.com/pi-top/pi-top-4-Miniscreen/releases) (23 December) and
[pi-topd 5.8.2-1](https://github.com/pi-top/pi-topd/releases) (16 November); the Python SDK was at 0.35.0 in the store and
[0.36.1](https://github.com/pi-top/pi-top-Python-SDK/releases) on GitHub. "Check update" only looks at the store, so it does not report
these. None of them has been tried here; the fixes in this repository are made for the store's versions.

## Code review fixes (28 December 2026)

**Installed on the test device on 28 December 2026** with `install.sh` (from a copy of this folder); the store there is now at 50.

- Store priority 50, so apt cannot replace the changed packages with newer ones. With it, apt's "Candidate" stays the installed
  version, so `pitop-update-check` now asks `apt-cache madison`, and a new download needs `package/bookworm` (`INSTALL.md`).
- A switch whose state cannot be read shows "unknown" and stays usable (`menu-action-page-fix.py`); a slow refresh no longer replaces
  "processing".
- Tailscale page: keeps waiting for the phone while the screensaver is on, stops when the page is left.
- Join network: nothing of a network's name is written into the profile as text; a refused profile is deleted; nmcli errors say
  "Search failed"; a second Wi-Fi adapter counts as the hotspot only if it is one.
- Devices: only phones stay paired after "Pair phone" (other new devices are removed, a tablet too); the found list scrolls past 5;
  "Forget all?" starts on No and no longer blocks the buttons; the menu and the sound watcher take turns; earphones that do not get
  ready are tried 3 times; pairing waits for the device instead of fixed times.
- `config-fix.py` corrects `pi-topd`'s reading of `config.txt` (pi-top's issue 224); the installer no longer puts `[all]` back.
- The installer and `relax.sh` stop if `orig` holds two versions of a package.
- Update check: no LOOK FIRST for a systemd point release or a new `raspi-config`; `wpasupplicant` and `firmware-brcm80211` are
  watched. The update page's answer uses the smaller font.
- The menu scripts refuse to run twice (except `menu-update-check-page.py`, which may), and the Tailscale one changes all or nothing.

**Tested:** `update-check-test.py`; on the PC with pretend parts: the Wi-Fi and Bluetooth helpers and `config-fix.py`. On the test
device, on a temporary copy: `relax.sh` built all packages, second runs changed nothing, the real `config.txt` came back unchanged, and
the new menu was driven with pretend answers (Devices, unknown state, Forget, Tailscale, update font). **Not tried:** pairing a real
phone or earphones, joining a real network with the new helper, the whole `install.sh`.

**After installing (28 December 2026):** `install.sh` ran to the end (13 packages reinstalled, none upgraded or removed), the public update
check answered SAFE with the store at 50, and after a restart the services ran and the menu tests passed on a copy of the menu (EXPERIMENTAL
list, Join network, Tailscale, update check rules). Still not tried: pairing a real phone or earphones, joining a real network.

## pi-top's menu

`pt-miniscreen` 7.13.0-1. All of these fixes and additions are applied by `relax.sh`.

- **Games** (`menu-user-fix.py`): the menu starts them as the desktop's user. Without a desktop it now uses user 1000.
- **Pong** (`pong-fix.py`): the original can lose the ball and give no new one. The simulation `pong-test.py` lost the ball in 334 of 2000
  matches before the fix and in 0 of 2000 after.
- **Wi-Fi on/off** in Settings (`menu-wifi-toggle.py`, uses `nmcli radio wifi`). Tested 25 December 2026 by running its code: off, then on,
  and the normal Wi-Fi came back. Also used from the screen. Not yet tried with the hotspot on. Off cuts SSH.
- **Bluetooth on/off** in Settings (`menu-bluetooth-toggle.py`). The pairing page (Bluetooth icon on the first page) turns Bluetooth on again.
  The icon shows even when Bluetooth is off.
- **Bluetooth Encrypted GATT** (`menu-encryption-fix.py`): the original restarts Further even when it is switched off.
- **Fan** in Settings (`menu-fan-item.py`, `fan-floor.py` installed as `/usr/local/bin/pitop-fan-floor`, `pitop-fan-floor@.service`): Auto,
  Medium (speed 4 or more), High (7 or more). After a restart it is Auto.
- **Temperature** (`menu-temperature-page.py`): on the main screen and on a new page in System.
- **Cloudflare DNS** (`menu-dns-fix.py`): the original needs `resolvconf`, which Trixie lacks. It now uses a NetworkManager setting.
- **Reset Display** (`menu-display-reset-fix.py`): the original uses X11 tools. It now uses `wlr-randr` and `wlopm` on the Wayland desktop.
  Tried on 26 December 2026 with `rpd-wayland-core` and an HDMI monitor: after lowering the resolution by hand, the item restored it.
- Guacamole is hidden unless a setting turns it on.

## Wi-Fi hotspot

`wifi-ap-sta` 0.12.0-4 from pi-top. After installing it, run `sudo python3 trixie/wifi-ap-fix.py ""` (same channel as the normal Wi-Fi, valid
hardware address, no `dhclient`, a failure leaves Wi-Fi alone). Tested on, off and on after a restart, with the normal Wi-Fi (5 GHz) still
connected; a phone joined and had internet. Its password is random and kept in `/etc/default/wifi-ap-sta`. It can be switched off from the
menu. Not tested: no known Wi-Fi, or a 5 GHz radar channel (52 to 144, where a hotspot is likely to fail). The radio can do the hotspot and
the normal Wi-Fi only on one channel.

## Further

`further-link` 5.11.2-2 installs and can be switched on from the menu. **It has no password:** whoever reaches port 8028 can run programs, and
may even ask for the user root. So `trixie/further-safe.conf` (in `/etc/systemd/system/further-link.service.d/safe.conf`) runs it as
`further`, a system user of its own (28 December 2026; `INSTALL.md` has the `useradd` line), with no sudo and without `/home`, the boot
partition, mounted drives, `/var/www` or the hotspot password. Its programs run in `/var/lib/further-link`, not `/tmp`: `lgpio` makes a file
where a program runs, and one left in `/tmp` by another user stops the next. **Still true:** anyone on the network can use the pi-top's
parts and network through it and read what any user can. Projects sent from Further no longer show in the menu's Projects (that looks in
the desktop user's home; do not join the two, or Further could leave programs that run as that user). Tested on the device with
`trixie/further-test.py` and by code (a program drew on the small screen, a terminal opened); not from pi-top's website. Its Bluetooth
server logs "Error creating bluetooth device", with the old setting too. The menu's switch also makes it start at each
start, so switch it off after use. When installing it, stop it from starting before `safe.conf` is in place.
`pt-web-vnc-desktop.service` comes with it and is for a desktop: disable it. `trixie/further-dbus-fix.py` corrects its Bluetooth pairing for
Trixie; pairing mode starts, but no device has been paired.

## Bluetooth devices (experimental)

It works, but is very flaky. Say so wherever the feature is offered. Whether Trixie with a desktop does better is not tested; the one built-in
radio stays the same.

- One of pi-top's packages leaves `/usr/lib/systemd/system/bluetooth.service.d/10-experimental-mode.conf`, which lets Bluetooth serve only
  Further. `trixie/bluetooth-audio.conf` (install as `/etc/systemd/system/bluetooth.service.d/20-audio.conf`) replaces it. `relax.sh` does not
  install it.
- Sound uses `bluez-alsa-utils` and `libasound2-plugin-bluez`, not PipeWire.
- The menu section **EXPERIMENTAL** has a disclaimer, then **Devices**: pair a phone (3 minutes in which any device is accepted), find
  earphones or a mouse, choose speaker or earphones, louder and quieter, see what is connected, forget devices. Parts:
  `trixie/pitop-bluetooth.py` (install as `/usr/local/bin/pitop-bluetooth`), `trixie/pitop-bt-sound.service`,
  `trixie/menu-bluetooth-page.py`.
- **Limit:** phone music relayed through the pi-top to Bluetooth earphones breaks up, because the one radio does both. A bigger buffer
  (`trixie/bluealsa-aplay-buffer.conf`, install as `/etc/systemd/system/bluealsa-aplay.service.d/buffer.conf`) helps a little. So the last one
  to connect wins: a phone disconnects the earphones and the other way round.
- "Pair phone" first drops old, unconnected phone entries, even if it is pressed by mistake.
- A tablet that says it is a computer is not kept by "Pair phone".
- Some earbuds offer both directions and a plain connect picks the wrong one: use
  `busctl call org.bluez <device> org.bluez.Device1 ConnectProfile s 0000110b-0000-1000-8000-00805f9b34fb`.
- A mouse pairs, but there is no pointer without a desktop. A keyboard is not tested. A phone and earbuds reconnected by
  themselves after a restart, and saved earbuds connected again from the list (tried on the device).

## Power, fan and battery

- **Power button:** hold it 3 to 4 seconds and let go to shut down; one press starts it again. Holding much longer cuts the power abruptly.
- After a shutdown with the charger connected, the hub shows its own charging icon. With the charger out, everything goes off.
- **Fan:** the hub controls it and `pi-topd` tells it the temperature. `heat-test.py` and `fan-steps.py` check it. After manual control,
  automatic once stayed at speed 2 for a while. No `gpio-fan` overlay is needed.
- **Charge limit:** none found in pi-top's software or online. The hub has an undocumented "battery storage mode" (I2C address 0x11, register
  0xB0) that pi-top's programs never write. Not tried.
- `i2cget` reads this hub wrongly (all zeros). Read it only with pi-top's `I2CDevice` and `set_delays`.

## Firmware

Checked 25 December 2026. Only the Raspberry Pi bootloader was updated.

- **Raspberry Pi bootloader:** Trixie's service `rpi-eeprom-update` may queue an update on the first start. It is written to the board, not the
  card, so it also affects the original card. To cancel before restarting: `sudo rpi-eeprom-update -r`.
  **Updated on the test device on 25 December 2026**, from 25 January 2022 to 17 November 2026, with `sudo rpi-eeprom-update -a` and a
  restart. Settings were kept; no failed services; small screen service, Wi-Fi, sound cards, I2C, SPI, battery and charging reported as
  before. The power button and a full power-off with the charger out were checked over later restarts (26 December 2026). The original card
  still starts after the update, with no failed services and pi-top's services running (26 December 2026). The automatic service stays off.
- pi-top asks for `WAKE_ON_GPIO=0` and `POWER_OFF_ON_HALT=1` on some Pi 4 boards. Power-off worked here without changing them.
- **pi-top [4] hub:** 5.4 on board version 9 here; newest is 5.6 for boards 9 and 10
  (https://github.com/pi-top/pi-top-Firmware-Updater). Its listed change is a deep sleep after 10 days unused. Some people could not install it:
  https://forum.pi-top.com/t/unable-to-upgrade-firmware-for-pt4-hub/2709.

**Icons** (25 December 2026): EXPERIMENTAL (vessels that bubble and foam), Devices (our own bold Bluetooth sign; pi-top's 29 pixel one was
cut off) and Join network (the Wi-Fi symbol) are drawn by our scripts and animated. Installed, tested on a copy of the menu and looked at on the screen.

## Tailscale (experimental)

EXPERIMENTAL section, "Tailscale", between Join network and Devices: sign in by scanning a QR code with a phone, switch off and on, sign out.

- Installed on the test device on 26 December 2026: `tailscale` 1.106.6 from Tailscale's own store (`debian/trixie`, the device is
  `ID=debian`, arm64) and `python3-qrcode` 8.2 from Debian. **Signed out** after the tests. Optional for others (`INSTALL.md`).
- `trixie/pitop-tailscale.py`, installed as `/usr/local/bin/pitop-tailscale`: `status`, `login [new]`, `on`, `off`, `logout`, answers in
  JSON. `login` leaves `tailscale up` running for 10 minutes and returns the sign-in address.
- `trixie/menu-tailscale-page.py`: the page and its icon. The code is drawn with 2 dots a square (29 squares for a 47 character address).
  It also patches `app.py` so that the screensaver does not cover the code for 5 minutes (the screen still dims).
- **Tested before signing in:** all buttons and messages on a copy of the menu with pretend answers.
- **Done by hand on the device, no need to repeat** (26 December 2026, checked over SSH where possible): sign in by scanning the code (a code
  started about 20 minutes earlier and not used was still accepted, so "Sign in" keeps showing it); the screen dims and the code stays, with no
  screensaver, for 2 minutes; switch off and on without a new sign-in; names resolve with the Cloudflare switch on and off; the hotspot with
  Tailscale on (a phone loaded a page); Tailscale comes back after a restart; sign out, after which DNS is NetworkManager's again; "Sign in"
  after that gives a new code. Signed out at the end.
- **Cloudflare and Tailscale:** if the owner's Tailscale network sets its own DNS servers to override local ones, they win: the menu shows
  Cloudflare DNS as on, but it is not used until Tailscale is off. Switching it then leaves a "resolv.conf overwritten" health warning, gone
  after a restart. A Tailscale network without its own DNS servers was not tried.
- Not tested: scanning a code after the screen has dimmed, and a network where new devices need approval.

## Join network (experimental)

EXPERIMENTAL section, "Join network" (moved out of Settings on 25 December 2026, so that nobody asks pi-top for support with a
feature pi-top did not make; it stays there even though the planned tests pass). Written and installed on the test device on 25 December 2026; tried by hand the same day. Chosen over
Comitup (a setup page on a phone), which stays a possible later step.

- `trixie/pitop-wifi.py`, installed as `/usr/local/bin/pitop-wifi`: `scan`, `join HEX` and `forget HEX` (the network's name as hex
  digits), answers in JSON. The password comes from standard input and goes into a file that only root can read
  (`/etc/NetworkManager/system-connections/pitop-*.nmconnection`), never onto a command line or into a log.
- A new network connects by itself only after it has worked once. After a success, older saved entries for the same network are deleted.
  After a failure the new entry is deleted and the earlier network is connected again.
- `trixie/menu-wifi-join-page.py`: the page and its animated Wi-Fi icon (`trixie/menu-bluetooth-page.py` puts it in the section, so it runs after).
  Tested on a copy of the menu and installed on the test device after the move; looked at on the screen. The menu always leaves a page on X, so the script also adds a small hook to `root.py`: a page
  with a method `handle_button_event` gets every button first, and returns True when the menu should do nothing more.
- Saved networks offer Join or Forget (No is chosen first). Saved ones out of reach are listed too, with Forget only. The connected one
  cannot be forgotten.
- `join` and `forget` wait for each other (`/run/pitop-wifi.lock`). Without that, a forget during a join deleted the network to go back to,
  and the pi-top stayed offline until a network was joined on the screen. Tests of `forget` use only an invented network.
- It refuses while the hotspot is on (one radio, one channel) or Wi-Fi is off. Hidden networks, WEP and networks that need a user name are
  not listed.

**Tested over SSH:** wrong password on another network and on the current one, a network that does not exist, and joining the saved network
again: each time the pi-top came back by itself, in 4 to 37 seconds. Odd characters and accents in names and passwords are kept. The page
was tested on a copy of the menu with pretend networks.

**Done by hand on the screen, no need to repeat** (25 December 2026, confirmed in the pi-top's log): a new network with the right password,
three times, once with no saved network left; a wrong password, and the earlier network came back 8 seconds after the refusal; joining a
saved network; Forget. Also, from what the screen said (not checked in the log): opening the page with Wi-Fi off ("Wi-Fi is off"), and
choosing a network with the hotspot on ("Switch the hotspot off first"). After a restart, with a network joined on this page, the main screen showed an IP address without
anything being done by hand.
An open network (a phone's
hotspot) was joined without being asked for a password.

**All the planned tests on the screen are done.**

**Seen once, cause unknown:** about a minute after going from one network back to the other, the pi-top could not be reached from the PC for
about 4 minutes, although it reported being connected. It could be reached again after Wi-Fi was switched off and on from the menu.
**Seen again on 28 December 2026**, right after `wifi-ap-sta stop` (2 seconds after the hotspot had come on): "connected", but no data for 28
minutes, until Wi-Fi was switched off and on. Five more stops the same day were fine. The cause is still unknown.

### Sign-in pages (hotel, café)

Written and installed on the test device on 28 December 2026. **Not tried at a real sign-in page.** No monitor: a phone or computer
connected to the pi-top's hotspot signs in, and the network accepts the pi-top.

- `join` switches the hotspot off, joins, and switches it on again. A portal is found by fetching a test page from
  `nmcheck.gnome.org` over `wlan0`; if something else answers, the hotspot is switched on and the screen shows its name, password and
  "open neverssl.com", then "Signed in". Choosing the connected network in the list shows that screen again.
- **Tested on the device, by code:** joining with the hotspot on (16 s, hotspot on again by itself); a wrong password with the hotspot on (back on the
  earlier network, hotspot on again); a pretend sign-in page (another page in place of the check's address: seen, hotspot on by itself, and "open"
  once it was gone); the page's screens and buttons in a copy of the menu.
- **Tested by hand on the screen, no need to repeat** (28 December 2026, pretend sign-in page): with the hotspot on, joined another network; a phone
  on the hotspot, mobile data off, opened `neverssl.com`; the screen changed by itself to "Signed in!"; then back to the first network, and the
  hotspot came on again.
- Could still fail: Cloudflare or Tailscale DNS (the screen says to switch them off), a 5 GHz radar channel (the hotspot cannot start;
  joining on 2.4 GHz is not built), a network with several access points on different channels.

## Check update (experimental)

EXPERIMENTAL section, "Check update", above Devices. Written, installed and tested on the test device on 27 December 2026.

- `trixie/pitop-update-check.py`, installed as `/usr/local/bin/pitop-update-check` (needs root): `apt-get update`, `apt-get -s full-upgrade`
  and `apt-cache policy` for pi-top's packages. Its last line is the answer in JSON; an answer without it counts as not finished. Reasons go to
  `/var/log/pitop-update-check.txt`. It installs nothing.
- `apt-get update` needs `APT::Update::Error-Mode=any`: without it, it succeeds offline and the old lists pass for new ones. "Connect to the
  internet first" means that no package store answered within 15 seconds. That is asked before `apt-get update`: with Wi-Fi switched
  off, the update waited 2 minutes 42 seconds, until Wi-Fi was back, and then answered SAFE (27 December 2026).
- pi-top's store is asked too, so a newer pi-top package shows even when apt holds it back (its version limits).
- The verdict's rules are at the top of the script and in `judge()`; `trixie/update-check-test.py` tests them with pretend apt output.
  They are a judgement, not a proof: WAIT and LOOK FIRST have never been seen with real updates.
- Any update of `raspi-firmware` or `rpi-eeprom` gives LOOK FIRST (added 27 December 2026, tested with pretend output only; the test device
  still has the earlier script).
- `trixie/menu-update-check-page.py`: the page and its icon (two arrows going round). It only adds its own entry to the list of pages, so
  items that others add to the section can stay.
- **Tested on the device:** all answers and messages on a copy of the menu; a real check (SAFE, nothing waiting, 9 seconds); offline with
  `sudo unshare -n pitop-update-check` (the checker alone gets no network); `relax.sh` rebuilt the packages with the item in them.
- **Done by hand on the screen, no need to repeat** (27 December 2026): the check online, and with Wi-Fi off after the fix. It works.
  The icon was changed after that; its drawing is the one the owner uses in their own backup project.

## README

The comic `docs/experimental.svg` and the warning above it repeat the menu's disclaimer (`trixie/menu-bluetooth-page.py`): change them together.
The menu's fifth screen ("Not made by pi-top...") is in the README's warning, not in the comic.
The gadget in it is made up, on purpose not a picture of the pi-top [4].
`INSTALL.md` is the guide for other people: they get the packages from pi-top and only our scripts from here. On 25 December 2026 the
download names and `relax.sh` were checked on the device. Keep it in step with `trixie/`.
`install.sh` does everything after the download in one command (not the hotspot or Further). Run on 25 December 2026 on the already set up
device: it finished and the device came back as before. **Clean-card test, 25 December 2026:** the card was written again with a
fresh Trixie Lite and `INSTALL.md` steps 1 to 5 were followed. The installer stopped once (no `python3-pil`), now fixed in `install.sh`; the
fixed script itself has not run on a fresh system. Menu, Temperature, Fan, Wi-Fi off and on, Bluetooth and the EXPERIMENTAL section worked on
the screen. Hotspot and Further were not part of that run; they were installed on that card afterwards, the same day.

## Sources and licences

pi-top's code: https://github.com/pi-top/pi-topd, https://github.com/pi-top/pi-top-4-Miniscreen,
https://github.com/pi-top/pi-top-Python-SDK. The installed packages mark `pi-topd`, the SDK, `further-link` and `wifi-ap-sta` as Apache 2.0, and
`pt-miniscreen` (the menu) as proprietary: link to it, do not copy its code here. This repository is Apache 2.0 (see `NOTICE`).
