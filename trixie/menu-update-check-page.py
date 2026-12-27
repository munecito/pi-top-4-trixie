# Adds "Check update" to the EXPERIMENTAL section of pi-top's menu, above Devices. It runs pitop-update-check (see
# pitop-update-check.py), which installs nothing, and shows the answer on the whole small screen.
# Run after menu-bluetooth-page.py (which makes the section) and menu-tailscale-page.py.
import math
import sys
from PIL import Image, ImageDraw
package = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/"

page = r'''import json
import logging
import threading
import time
from subprocess import run

from pt_miniscreen.components.action_page import ActionPage
from pt_miniscreen.core.components.image import Image
from pt_miniscreen.core.utils import apply_layers, get_font, layer, offset_to_center
from pt_miniscreen.utils import get_image_file_path

logger = logging.getLogger(__name__)

HELPER = "/usr/local/bin/pitop-update-check"
PROBLEMS = {
    "internet": "Connect to the\ninternet first",
    "busy": "Another update\nis running.\nTry later",
    "failed": "The check did\nnot finish",
}
one_at_a_time = threading.Lock()


def check():
    """The words for the screen. Only an answer in the helper's last line counts as a finished check."""
    try:
        with one_at_a_time:
            done = run([HELPER], capture_output=True, text=True, timeout=900)
        result = json.loads(done.stdout.strip().splitlines()[-1])
        if "error" in result:
            logger.error(f"Update check: {result['error']}: {done.stderr.strip()[-500:]}")
            return PROBLEMS[result["error"]]
        logger.info(f"Update check: {result}")
        words = f"pi-top: {result['pitop']} new\nPi OS: {result['os']} new\n{result['answer']}"
        return words + time.strftime("\nat %H:%M")
    except Exception as e:
        logger.error(f"Update check failed: {type(e).__name__}: {e}")
        return PROBLEMS["failed"]


class UpdateCheckPage(ActionPage):
    def __init__(self, **kwargs):
        self._answered = False
        super().__init__(text="Check\nupdate", font_size=14, action=self._check, **kwargs)
        self.text_component.state.update({"align": "left"})
        self.icon = self.create_child(Image, image_path=get_image_file_path("menu/update-check.gif"))

    def _show(self, words, font_size, **style):
        # A Text takes a new size only as a font.
        self.text_component.state.update({"text": words, "font": get_font(font_size), **style})

    def _check(self):
        self._answered = False
        self._show("Checking", align="left", font_size=14)
        words = check()
        self._show(words, align="center", font_size=12)
        self._answered = True

    def render(self, image):
        # The answer gets the whole screen. Before that: a moving picture, then the words.
        if self._answered:
            return self.text_component.render(image)
        left = 48
        return apply_layers(image, [
            layer(self.icon.render, size=(25, 25), pos=(12, offset_to_center(image.height, 25))),
            layer(self.text_component.render, size=(image.width - left, image.height), pos=(left, 0)),
        ])
'''


def change(path, changes):
    s = open(package + path).read()
    for old, new in changes:
        assert s.count(old) == 1, (path, old, s.count(old))
        s = s.replace(old, new)
    return s


experimental = "pages/root/experimental_menu.py"
menu = open(package + experimental).read()
if "UpdateCheckPage" not in menu:
    imported = "from pt_miniscreen.pages.settings.wifi_join import JoinNetworkPage\n"
    # Only the list of pages: other additions may stand between the items.
    pages = [line for line in menu.splitlines(True) if line.lstrip().startswith("Pages=")]
    assert len(pages) == 1 and pages[0].count("BluetoothDevicesPage") == 1, pages
    menu = change(experimental, [
        (imported, "from pt_miniscreen.pages.settings.update_check import UpdateCheckPage\n" + imported),
        (pages[0], pages[0].replace("BluetoothDevicesPage", "UpdateCheckPage, BluetoothDevicesPage")),
    ])
open(package + "pages/settings/update_check.py", "w").write(page)


# An animated picture, drawn here: two arrows going round.
def arrows(turn):
    icon = Image.new("1", (25, 25), 0)
    draw = ImageDraw.Draw(icon)
    for start in (turn, turn + 180):
        draw.arc((3, 3, 21, 21), start, start + 125, fill=1, width=2)
        end = math.radians(start + 125)

        def point(radius, ahead):
            angle = end + ahead
            return 12 + radius * math.cos(angle), 12 + radius * math.sin(angle)

        draw.polygon([point(12, 0), point(4, 0), point(8.5, 0.75)], fill=1)  # arrowhead
    return icon


# Half a turn brings the same picture, so six of them loop smoothly.
frames = [arrows(turn) for turn in range(0, 180, 30)]
frames[0].save(package + "images/menu/update-check.gif", save_all=True, append_images=frames[1:], duration=150, loop=0)

# The menu file last, so that a failure before this leaves the menu as it was.
open(package + experimental, "w").write(menu)
