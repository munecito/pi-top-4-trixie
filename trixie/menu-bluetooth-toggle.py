# pi-top's menu has no way to turn Bluetooth off. This adds a "Bluetooth" on/off item to its Settings page, before
# "Bluetooth Encrypted GATT". It blocks and unblocks the radio with rfkill, so the choice stays after a restart. The menu runs as root.
import sys
pages = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/pages/"

page = '''from subprocess import check_output, run

from pt_miniscreen.components.action_page import ActionPage


def get_bluetooth_state():
    soft = check_output(["/usr/sbin/rfkill", "-n", "-o", "SOFT", "list", "bluetooth"], text=True, timeout=5)
    return "Enabled" if "unblocked" in soft.split() else "Disabled"


def toggle_bluetooth():
    change = "block" if get_bluetooth_state() == "Enabled" else "unblock"
    run(["/usr/sbin/rfkill", change, "bluetooth"], check=True, timeout=10)


class BluetoothPowerTogglePage(ActionPage):
    def __init__(self, **kwargs):
        super().__init__(
            text="Bluetooth",
            font_size=12,
            action=toggle_bluetooth,
            get_enabled_state=get_bluetooth_state,
            **kwargs,
        )
'''

menu = pages + "root/settings_menu.py"
s = open(menu).read()
assert "BluetoothPowerTogglePage" not in s, "already applied"
for old, new in [
    ("from pt_miniscreen.utils import get_image_file_path\n",
     "from pt_miniscreen.pages.settings.bluetooth_power_toggle import BluetoothPowerTogglePage\n"
     "from pt_miniscreen.utils import get_image_file_path\n"),
    ("            BluetoothEncryptedGattTogglePage,\n            DisplayResetPage,\n",
     "            BluetoothPowerTogglePage,\n            BluetoothEncryptedGattTogglePage,\n            DisplayResetPage,\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(pages + "settings/bluetooth_power_toggle.py", "w").write(page)
open(menu, "w").write(s)
