# pi-top's menu has no way to turn Wi-Fi off. This adds a "Wi-Fi" on/off item to its Settings page, before "Bluetooth" (run it
# after menu-bluetooth-toggle.py). NetworkManager keeps the choice after a restart. The menu runs as root.
# Off also cuts SSH and the hotspot, so only the menu (or a cable) gets the pi-top back.
import sys
pages = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/pages/"

page = '''from subprocess import check_output, run

from pt_miniscreen.components.action_page import ActionPage


def get_wifi_state():
    state = check_output(["/usr/bin/nmcli", "radio", "wifi"], text=True, timeout=5)
    return "Enabled" if state.strip() == "enabled" else "Disabled"


def toggle_wifi():
    change = "off" if get_wifi_state() == "Enabled" else "on"
    run(["/usr/bin/nmcli", "radio", "wifi", change], check=True, timeout=10)


class WifiPowerTogglePage(ActionPage):
    def __init__(self, **kwargs):
        super().__init__(
            text="Wi-Fi",
            font_size=12,
            action=toggle_wifi,
            get_enabled_state=get_wifi_state,
            **kwargs,
        )
'''

menu = pages + "root/settings_menu.py"
s = open(menu).read()
assert "WifiPowerTogglePage" not in s, "already applied"
for old, new in [
    ("from pt_miniscreen.utils import get_image_file_path\n",
     "from pt_miniscreen.pages.settings.wifi_power_toggle import WifiPowerTogglePage\n"
     "from pt_miniscreen.utils import get_image_file_path\n"),
    ("            BluetoothPowerTogglePage,\n",
     "            WifiPowerTogglePage,\n            BluetoothPowerTogglePage,\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(pages + "settings/wifi_power_toggle.py", "w").write(page)
open(menu, "w").write(s)
