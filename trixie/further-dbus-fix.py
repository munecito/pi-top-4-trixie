# Further's Bluetooth pairing imports dbus_next, but pi-top's own Bluetooth library uses dbus_fast. Same class, new name.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/further_link/util/bluetooth/pairing.py"
s = open(p).read(); old = "from dbus_next.errors import DBusError\n"
assert s.count(old) == 1
open(p, "w").write(s.replace(old, "from dbus_fast import DBusError\n"))
