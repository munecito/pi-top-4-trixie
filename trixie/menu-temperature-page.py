# Adds a temperature page to the System part of pi-top's menu, after the CPU page. It shows the Pi's processor temperature.
import sys
pages = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/pages/"

page = '''from pt_miniscreen.core.component import Component
from pt_miniscreen.core.components.text import Text
from pt_miniscreen.core.utils import apply_layers, layer


def get_temperature():
    with open("/sys/class/thermal/thermal_zone0/temp") as sensor:
        return f"{round(int(sensor.read()) / 1000)} \\N{DEGREE SIGN}C"


class TemperaturePage(Component):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title = self.create_child(Text, text="Pi temperature", font_size=12, align="center")
        self.value = self.create_child(
            Text, text=get_temperature(), get_text=get_temperature, get_text_interval=2,
            font_size=28, align="center", vertical_align="center",
        )

    def render(self, image):
        title_height = 16
        return apply_layers(
            image,
            [
                layer(self.title.render, size=(image.width, title_height), pos=(0, 1)),
                layer(self.value.render, size=(image.width, image.height - title_height), pos=(0, title_height)),
            ],
        )
'''

menu = pages + "root/system_menu.py"
s = open(menu).read()
assert "TemperaturePage" not in s, "already applied"
for old, new in [
    ("from pt_miniscreen.utils import get_image_file_path\n",
     "from pt_miniscreen.pages.system.temperature import TemperaturePage\n"
     "from pt_miniscreen.utils import get_image_file_path\n"),
    ("                CPUPage,\n", "                CPUPage,\n                TemperaturePage,\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
menu_text = s

# The same temperature on the main screen, on its own line between the battery and the IP address.
overview = pages + "root/overview.py"
s = open(overview).read()
for old, new in [
    ("from pt_miniscreen.pages.root.bluetooth_pairing import BluetoothPairingPage\n",
     "from pt_miniscreen.pages.root.bluetooth_pairing import BluetoothPairingPage\n"
     "from pt_miniscreen.pages.system.temperature import get_temperature\n"),
    ("        self._ip_read_at = monotonic()\n        # in the IP's place",
     "        self._ip_read_at = monotonic()\n"
     "        self.temperature_text = self.create_child(\n"
     "            Text, text=get_temperature(), get_text=get_temperature, get_text_interval=2,\n"
     "            font_size=IP_FONT_SIZE, align=\"center\", wrap=False,\n"
     "        )\n"
     "        # in the IP's place"),
    ("            header\n            + [\n",
     "            header\n"
     "            + (\n"
     "                []\n"
     "                if updating or self.state[\"behind_portal\"]\n"
     "                else [layer(self.temperature_text.render, size=(image.width, IP_FONT_SIZE), pos=(0, BATTERY_BOTTOM))]\n"
     "            )\n"
     "            + [\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
# Written only now, when both files could be changed.
open(pages + "system/temperature.py", "w", encoding="utf-8").write(page)
open(menu, "w").write(menu_text)
open(overview, "w").write(s)
