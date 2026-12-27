#!/bin/bash
# Makes local copies of pi-top's Bookworm packages that accept Trixie's newer Python parts (Depends, and Version gets +trixie3),
# and applies this project's fixes and menu items to them.
set -e; cd ~/pitop-work
twice=$(ls orig/*.deb | sed 's|^orig/||;s|_.*||' | sort | uniq -d)
[ -z "$twice" ] || { echo "Stopped: more than one version in ~/pitop-work/orig of:" $twice". Delete the old ones." >&2; exit 1; }
rm -rf b new; mkdir b new
for d in orig/pi-topd_* orig/python3-pitop-* orig/pt-miniscreen_* orig/further-link_*; do
  n=$(basename ${d%%_*}); dpkg-deb -R $d b/$n; c=b/$n/DEBIAN/control
  sed -i -E '/^Depends:/{s/python3-pyee \(<< 10\), //;s/python3-zmq \(<< 25(\.0\.0)?\), //;s/python3-numpy \(<< 1:2\.0\.0\), //;s/python3-rpi\.gpio \(<< 1\.0\.0\), python3-rpi\.gpio \(>= 0\.7\.0\)/python3-rpi-lgpio | python3-rpi.gpio (>= 0.7.0)/;s/, arping,/, iputils-arping | arping,/}' $c
  sed -i -E 's/^(Version: .*)$/\1+trixie3/' $c
  [ $n = pi-topd ] && python3 ~/pitop-work/config-fix.py b/$n
  [ $n = python3-pitop-miniscreen ] && python3 ~/pitop-work/pillow-fix.py b/$n
  [ $n = python3-pitop-miniscreen ] && python3 ~/pitop-work/screen-pin-fix.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-user-fix.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-action-page-fix.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-bluetooth-toggle.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-wifi-toggle.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-wifi-join-page.py b/$n  # also needs pitop-wifi; before menu-bluetooth-page.py
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/pong-fix.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-encryption-fix.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-fan-item.py b/$n  # also needs fan-floor.py and its service installed
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-temperature-page.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-dns-fix.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-display-reset-fix.py b/$n
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-bluetooth-page.py b/$n  # also needs pitop-bluetooth and its service
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-tailscale-page.py b/$n  # also needs pitop-tailscale; after menu-bluetooth-page.py
  [ $n = pt-miniscreen ] && python3 ~/pitop-work/menu-update-check-page.py b/$n  # also needs pitop-update-check; after menu-tailscale-page.py
  [ $n = further-link ] &&python3 ~/pitop-work/further-dbus-fix.py b/$n
  dpkg-deb --root-owner-group -Zxz -b b/$n new/ >/dev/null
done
