# Adds an "EXPERIMENTAL" section to pi-top's menu: a disclaimer, then "Join network"
# (made by menu-wifi-join-page.py, which must run first) and a "Devices" page to pair a phone, find earphones or a
# mouse, choose where sound goes and forget all devices. The work is done by pitop-bluetooth (see pitop-bluetooth.py).
import sys
from PIL import Image, ImageDraw
pages = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/pages/"

page = '''import json
import logging
import threading
from functools import partial
from subprocess import check_output, run

from pt_miniscreen.components.action_page import ActionPage, ActionState
from pt_miniscreen.components.confirmation_page import AppConfirmationPage
from pt_miniscreen.components.enterable_selectable_list import EnterableSelectableList
from pt_miniscreen.components.menu_page import MenuPage
from pt_miniscreen.components.mixins import Enterable
from pt_miniscreen.core.component import Component
from pt_miniscreen.core.components.text import Text
from pt_miniscreen.pages.root.projects.utils import Row
from pt_miniscreen.utils import get_image_file_path

logger = logging.getLogger(__name__)

HELPER = "/usr/local/bin/pitop-bluetooth"
PHONE_UNIT = "pitop-bt-phone"
VISIBLE_DEVICES = 5


class RefreshingActionPage(ActionPage):
    """An ActionPage that also notices changes it did not make itself."""

    def __init__(self, **kwargs):
        self._lock = threading.RLock()
        self._presses = 0
        super().__init__(**kwargs)
        self.create_interval(self._refresh, 3)

    def perform_action(self):
        with self._lock:
            self._presses += 1
            super().perform_action()

    def _refresh(self):
        # A failure here would end the refreshing, and a slow read must not replace "processing" after a press.
        if self.state["action_state"] == ActionState.PROCESSING:
            return
        presses = self._presses
        try:
            state = self._calculate_action_state()
        except Exception as e:
            logger.error(f"{self} failed to read its state: {e}")
            state = ActionState.UNKNOWN
        with self._lock:
            if presses == self._presses and self.state["action_state"] != ActionState.PROCESSING:
                self.state.update({"action_state": state})


def phone_window_open():
    return run(["systemctl", "is-active", "--quiet", PHONE_UNIT], timeout=10).returncode == 0


def toggle_phone_window():
    if phone_window_open():
        run(["systemctl", "stop", PHONE_UNIT], check=True, timeout=15)
        run(["bluetoothctl", "discoverable", "off"], timeout=10)
    else:
        run(["systemd-run", f"--unit={PHONE_UNIT}", "--collect", HELPER, "phone-window"], check=True, timeout=15)


def bluetooth_name():
    for line in check_output(["bluetoothctl", "show"], text=True, timeout=10).splitlines():
        if line.strip().startswith("Alias:"):
            return line.split(":", 1)[1].strip()
    return "this pi-top"


class PhonePage(RefreshingActionPage):
    def __init__(self, **kwargs):
        super().__init__(text="Pair phone", font_size=11, action=toggle_phone_window,
                         get_enabled_state=self._shown_state, **kwargs)

    def _shown_state(self):
        is_open = phone_window_open()
        self.text_component.state.update(
            {"text": "Visible as\\n" + bluetooth_name() if is_open else "Pair phone", "align": "center" if is_open else "right"}
        )
        return "Enabled" if is_open else "Disabled"

    def render(self, image):
        # The pi-top's name does not fit beside the status icon, so the text gets the whole screen while pairing is open.
        if self.text_component.state["text"] != "Pair phone":
            return self.text_component.render(image)
        return super().render(image)


class DevicePage(ActionPage):
    def __init__(self, address, name, **kwargs):
        self._address = address
        super().__init__(text=name, font_size=10, action=self._connect, get_enabled_state=self._connected, **kwargs)

    def _connect(self):
        run([HELPER, "pair", self._address], check=True, timeout=60)

    def _connected(self):
        info = run(["bluetoothctl", "info", self._address], capture_output=True, text=True, timeout=10).stdout
        return "Enabled" if "Connected: yes" in info else "Disabled"


def text_row(title):
    return partial(Row, title=title, enterable_component=None)


class FoundDevicesList(EnterableSelectableList):
    def __init__(self, **kwargs):
        # "virtual" lets the list scroll to any number of devices.
        super().__init__(Rows=[text_row("Searching...")], num_visible_rows=VISIBLE_DEVICES, virtual=True, **kwargs)
        threading.Thread(target=self._search, daemon=True).start()

    def _search(self):
        try:
            found = json.loads(check_output([HELPER, "scan"], text=True, timeout=60))
            rows = [
                partial(Row, title=d["name"], enterable_component=partial(DevicePage, d["address"], d["name"]))
                for d in found
            ] or [text_row("Nothing found")]
        except Exception as e:
            logger.error(f"Bluetooth search failed: {e}")
            rows = [text_row("Search failed")]
        self.update_rows(rows)


class EnterableTextPage(Component, Enterable):
    def __init__(self, text, component, **kwargs):
        super().__init__(**kwargs)
        self._component = component(self) if component else None
        self.text = self.create_child(Text, text=text, font_size=12, align="center", vertical_align="center")

    @property
    def enterable_component(self):
        return self._component

    def render(self, image):
        return self.text.render(image)


class FindPage(EnterableTextPage):
    def __init__(self, **kwargs):
        super().__init__("Connect earphones or mouse", lambda _: FoundDevicesList, **kwargs)


class OutputPage(RefreshingActionPage):
    def __init__(self, **kwargs):
        super().__init__(text="Sound", font_size=11, action=self._toggle, get_enabled_state=self._shown_state, **kwargs)

    def _toggle(self):
        run([HELPER, "output", "toggle"], check=True, timeout=30)

    def _shown_state(self):
        output = check_output([HELPER, "output"], text=True, timeout=10).strip()
        self.text_component.state.update({"text": "Sound: " + output})
        return "Enabled" if output == "earphones" else "Disabled"


class VolumePage(RefreshingActionPage):
    change = ""
    label = ""

    def __init__(self, **kwargs):
        super().__init__(text=self.label, font_size=11, action=self._step, get_enabled_state=self._shown_state, **kwargs)

    def _step(self):
        run([HELPER, "volume", self.change], check=True, timeout=30)

    def _shown_state(self):
        level = check_output([HELPER, "volume"], text=True, timeout=10).strip()
        self.text_component.state.update({"text": self.label + " " + level})
        return "Disabled" if level == "none" else "Enabled"


class LouderPage(VolumePage):
    change, label = "up", "Louder"


class QuieterPage(VolumePage):
    change, label = "down", "Quieter"


def connected_names():
    lines = check_output(["bluetoothctl", "devices", "Connected"], text=True, timeout=10).splitlines()
    return [line.split(" ", 2)[2] for line in lines if line.startswith("Device ")]


class ConnectedPage(Component):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.text = self.create_child(Text, text="Connected:", font_size=10, align="center", vertical_align="center")
        self.create_interval(self._refresh, 3)
        threading.Thread(target=self._refresh, daemon=True).start()

    def _refresh(self):
        try:
            names = connected_names()
        except Exception as e:  # keep what is shown: an error here would end the refreshing
            logger.error(f"Could not list the connected devices: {e}")
            return
        self.text.state.update({"text": "\\n".join(["Connected:"] + (names[:4] or ["nothing"]))})

    def render(self, image):
        return self.text.render(image)


def forget_devices():
    # In the background: the menu would ignore the buttons until it is done.
    def forget():
        try:
            run([HELPER, "forget"], check=True, timeout=60)
        except Exception as e:
            logger.error(f"Forgetting the devices failed: {e}")

    threading.Thread(target=forget, daemon=True).start()


class ForgetConfirmationPage(AppConfirmationPage):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selectable_list.select_next_row(animate_scroll=False)  # start on No


class ForgetPage(EnterableTextPage):
    def __init__(self, **kwargs):
        super().__init__(
            "Forget devices",
            lambda page: partial(ForgetConfirmationPage, parent=page, title="Forget all?", confirm_text="Yes",
                                 cancel_text="No", on_confirm=forget_devices),
            **kwargs,
        )


class BluetoothDevicesPage(MenuPage):
    def __init__(self, **kwargs):
        super().__init__(
            **kwargs,
            text="Devices",
            image_path=get_image_file_path("menu/devices.gif"),
            virtual_page_list=False,
            Pages=[ConnectedPage, PhonePage, FindPage, OutputPage, LouderPage, QuieterPage, ForgetPage],
        )
'''

experimental = '''from functools import partial

from pt_miniscreen.components.menu_page import MenuPage
from pt_miniscreen.core.component import Component
from pt_miniscreen.core.components.text import Text
from pt_miniscreen.core.utils import apply_layers, layer
from pt_miniscreen.pages.settings.bluetooth_devices import BluetoothDevicesPage
from pt_miniscreen.pages.settings.wifi_join import JoinNetworkPage
from pt_miniscreen.utils import get_image_file_path

# The disclaimer, one screen each, shown before the things it is about.
WARNINGS = [
    "EXPERIMENTAL!\\nThese features\\nmay work, or\\nthey may not.",
    "They may also\\nmake your pi-top\\nreach Mars,",
    "or run away\\nand elope to\\nmarry a\\nsentient A.I.",
    "and have little\\ncrypto mining\\nbabies.",
    "Not made by\\npi-top. Please\\ndon't ask them\\nfor help.",
]


class WarningPage(Component):
    def __init__(self, warning, **kwargs):
        super().__init__(**kwargs)
        self.text = self.create_child(Text, text=warning, font_size=11, align="center", vertical_align="center")

    def render(self, image):
        return self.text.render(image)


class ExperimentalMenuPage(MenuPage):
    def __init__(self, **kwargs):
        super().__init__(
            **kwargs,
            text="EXPERIMENTAL",
            font_size=10,
            image_path=get_image_file_path("menu/experimental.gif"),
            image_size=(27, 27),
            virtual_page_list=False,
            Pages=[partial(WarningPage, warning=w) for w in WARNINGS] + [JoinNetworkPage, BluetoothDevicesPage],
        )

    def render(self, image):
        # The word is too long for the usual title position, so the icon and the title sit further left.
        return apply_layers(image, [
            layer(self.cover_image.render, size=(27, 27), pos=(1, 18)),
            layer(self.title.render, size=(image.width - 31, 12), pos=(31, 27)),
        ])
'''

root = pages[:-len("pages/")] + "root.py"
s = open(root).read()
assert "ExperimentalMenuPage" not in s, "already applied"
for old, new in [
    ("from pt_miniscreen.pages.root.network_menu import NetworkMenuPage\n",
     "from pt_miniscreen.pages.root.experimental_menu import ExperimentalMenuPage\n"
     "from pt_miniscreen.pages.root.network_menu import NetworkMenuPage\n"),
    ("                SettingsMenuPage,\n", "                SettingsMenuPage,\n                ExperimentalMenuPage,\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(pages + "settings/bluetooth_devices.py", "w").write(page)
open(pages + "root/experimental_menu.py", "w").write(experimental)
open(root, "w").write(s)

# Two animated pictures, drawn here.
def save_animation(name, frames, milliseconds):
    path = pages[:-len("pages/")] + "images/menu/" + name
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=milliseconds, loop=0)


# A flask and a test tube that bubble and foam over.
frames = []
for f in range(6):
    icon = Image.new("1", (27, 27), 0)
    draw = ImageDraw.Draw(icon)
    draw.line([(3, 9), (11, 9)], fill=1)  # flask's rim
    draw.line([(5, 9), (5, 14), (1, 23), (1, 25), (2, 26), (12, 26), (13, 25), (13, 23), (9, 14), (9, 9)], fill=1)
    draw.polygon([(3, 20), (11, 20), (12, 23), (12, 25), (2, 25), (2, 23)], fill=1)  # liquid
    draw.line([(17, 12), (25, 12)], fill=1)  # test tube's rim
    draw.line([(18, 12), (18, 24), (20, 26), (22, 26), (24, 24), (24, 12)], fill=1)
    draw.rectangle([(19, 19), (23, 24)], fill=1)
    draw.line([(20, 25), (22, 25)], fill=1)
    # bubbles rising through the liquid and the glass
    for x, start, bottom in [(5, 0, 24), (9, 3, 24), (21, 1, 23)]:
        draw.point((x, bottom - (f + start) % 6), fill=0)
    for x, start, bottom in [(7, 2, 18), (21, 4, 18)]:
        draw.point((x, bottom - (f + start) % 6), fill=1)
    # foam swelling at both mouths, with a drip down the side
    for i, (x, y) in enumerate([(3, 6), (6, 5), (9, 6), (18, 9), (21, 9)]):
        grow = (f + i * 2) % 6 < 3
        draw.ellipse([(x, y - grow), (x + 2 + grow, y + 2)], fill=1)
    draw.line([(3, 10), (3, 10 + f)], fill=1)
    draw.line([(26, 13), (26, 13 + (f + 3) % 6)], fill=1)
    # bubbles flying off
    for x, start, top in [(4, 0, 0), (10, 3, 0), (22, 2, 2)]:
        rise = (f + start) % 6
        y = top + 5 - rise
        if rise < 4:
            draw.ellipse([(x, y), (x + 2, y + 2)], outline=1)
        else:
            draw.point((x + 1, y + 1), fill=1)
    frames.append(icon)
save_animation("experimental.gif", frames, 180)

# The Bluetooth sign, bold like pi-top's pictures, with signals blinking beside it.
frames = []
for signals in (False, True):
    icon = Image.new("1", (25, 25), 0)
    draw = ImageDraw.Draw(icon)
    for x in (0, 1):  # every line twice, side by side
        draw.line([(11 + x, 2), (11 + x, 22)], fill=1)
        draw.line([(6 + x, 7), (16 + x, 17), (11 + x, 22)], fill=1)
        draw.line([(6 + x, 17), (16 + x, 7), (11 + x, 2)], fill=1)
    if signals:
        draw.rectangle([(3, 11), (5, 13)], fill=1)
        draw.rectangle([(19, 11), (21, 13)], fill=1)
    frames.append(icon)
save_animation("devices.gif", frames, 500)
