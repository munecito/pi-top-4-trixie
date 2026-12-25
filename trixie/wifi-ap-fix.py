# Adapts pi-top's hotspot program (wifi-ap-sta 0.12.0) to Trixie. Run on the pi-top after installing it: sudo python3 wifi-ap-fix.py ""
# 1. The radio can run the hotspot and the normal Wi-Fi only on one channel, but the program always asked for 2.4 GHz. It now uses the
#    channel of the normal Wi-Fi, and waits up to 15 seconds for that to connect (needed after a restart).
# 2. The default hardware address of the hotspot started with 99, which marks a group address that no device may use.
# 3. Stopping called dhclient, which Trixie does not install, so switching off ended with an error.
# 4. With the hotspot on, it runs again each time the network service starts, and a failure there stopped all Wi-Fi. A failure is now
#    ignored, so the normal Wi-Fi stays.
import sys
p = sys.argv[1] + "/usr/bin/wifi-ap-sta"
s = open(p).read()
for old, new in [
    ("_create_network_manager_connection() {\n",
     "_create_network_manager_connection() {\n"
     "\tlocal channel=\"\" band=(802-11-wireless.band bg) tries\n"
     "\tfor tries in $(seq 1 15); do\n"
     "\t\tchannel=$(iw dev \"${WIFI_IFACE}\" info | awk '$1 == \"channel\" {print $2}')\n"
     "\t\t[[ -n \"${channel}\" ]] && break\n"
     "\t\tsleep 1\n"
     "\tdone\n"
     "\tif [[ -n \"${channel}\" ]]; then\n"
     "\t\t((channel > 14)) && band=(802-11-wireless.band a)\n"
     "\t\tband+=(802-11-wireless.channel \"${channel}\")\n"
     "\tfi\n"),
    ("\t\t802-11-wireless.band bg \\\n", "\t\t\"${band[@]}\" \\\n"),
    ("ExecStartPost=/usr/bin/wifi-ap-sta configure", "ExecStartPost=-/usr/bin/wifi-ap-sta configure"),
    ("99:88:77:66:55:44", "9a:88:77:66:55:44"),
    ("\tdhclient -r \"${WIFI_IFACE}\"\n", "\tif command -v dhclient >/dev/null; then dhclient -r \"${WIFI_IFACE}\"; fi\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(p, "w").write(s)
