# Adds a "Tailscale" page to the EXPERIMENTAL section of pi-top's menu: the owner signs the pi-top in to their own Tailscale
# account by scanning a QR code with a phone, switches it on or off, and signs out again. The work is done by
# pitop-tailscale (see pitop-tailscale.py). Run after menu-wifi-join-page.py (which lets a page handle the buttons) and
# menu-bluetooth-page.py (which makes the section). The QR code needs python3-qrcode.
import sys
from PIL import Image, ImageDraw
package = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/"

page = r'''import json
import logging
import threading
from subprocess import run
from time import monotonic

from PIL import ImageDraw

from pt_miniscreen.components.mixins import Enterable
from pt_miniscreen.core.component import Component
from pt_miniscreen.core.components.image import Image
from pt_miniscreen.core.components.text import Text
from pt_miniscreen.core.utils import apply_layers, get_mono_font, layer
from pt_miniscreen.utils import ButtonEvents, get_image_file_path

logger = logging.getLogger(__name__)

HELPER = "/usr/local/bin/pitop-tailscale"
COLUMNS = 21  # characters of the small font across the screen
CODE_LASTS = 600  # seconds that the code is waited on, as long as pitop-tailscale waits
STAY_LIT = 300  # seconds that the code keeps the screensaver away; not for longer (OLED wear)

PROBLEMS = {
    "internet": "No answer.\nIs the pi-top\non the internet?",
    "failed": "That did not work",
}


def helper(*command):
    try:
        done = run([HELPER, *command], capture_output=True, text=True, timeout=60)
        return json.loads(done.stdout)
    except Exception as e:
        logger.error(f"pitop-tailscale {command[0]} failed: {type(e).__name__}")
        return {"error": "failed"}


class TailscaleScreen(Component):
    """One screen for all the steps: "wait", "choice", "code" and "message"."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs, initial_state={"drawing": 0})
        self._lock = threading.RLock()
        self._left = threading.Event()  # set when the menu removes this page
        self._step = "wait"
        self._text = ""
        self._lines = []  # above a choice
        self._options, self._option = [], 0  # of a choice: pairs of a word and what it does
        self._url = ""
        self._code_since = 0
        self._run("Checking...", "status")

    def cleanup(self):
        self._left.set()

    @property
    def keep_awake(self):
        """Read by the menu before it starts the screensaver."""
        return self._step == "code" and monotonic() - self._code_since < STAY_LIT

    def _redraw(self):
        self.state.update({"drawing": self.state["drawing"] + 1})

    def _run(self, text, *command):
        self._text, self._step = text, "wait"
        self._redraw()
        threading.Thread(target=self._answered, args=command, daemon=True).start()

    def _answered(self, *command):
        result = helper(*command)
        with self._lock:
            self._show(result, command[0])

    def _message(self, text):
        self._text, self._step = text, "message"
        self._redraw()

    def _offer(self, lines, options):
        self._lines, self._options, self._option = lines, options, 0
        self._step = "choice"
        self._redraw()

    def _show(self, result, command):
        state = result.get("state")
        sign_out = ("Sign out", self._confirm_sign_out)
        if "error" in result:
            self._message(PROBLEMS.get(result["error"], "That did not work"))
        elif state == "missing":
            self._message("Tailscale is not\ninstalled.\nSee INSTALL.md")
        elif state == "approve":
            self._message("Approve this pi-top\nin your Tailscale\nadmin page")
        elif state == "on":
            self._offer([result["account"] or "Signed in", result["address"]],
                        [("Switch off", lambda: self._run("Switching off...", "off")), sign_out])
        elif state == "off":
            self._offer(["Switched off", result["account"]],
                        [("Switch on", lambda: self._run("Switching on...", "on")), sign_out])
        elif state == "signedout" and command == "login" and result["url"]:
            self._show_code(result["url"])
        elif state == "signedout":
            self._offer(["Not signed in", "to Tailscale"],
                        [("Sign in", lambda: self._run("Getting a code...", "login"))])
        else:
            self._message("Tailscale is not\nready yet.\nTry again soon")

    def _show_code(self, url):
        self._url, self._code_since, self._step = url, monotonic(), "code"
        self._redraw()
        threading.Thread(target=self._wait_for_phone, args=(self._code_since,), daemon=True).start()

    def _wait_for_phone(self, since):
        """Looks every few seconds whether the phone has signed the pi-top in."""
        while not self._left.wait(3):  # also while the screensaver covers the page
            result = helper("status")
            with self._lock:
                if self._step != "code" or self._code_since != since:
                    return
                if result.get("state") in ("on", "off", "approve"):
                    self._show(result, "status")
                    return
                if monotonic() - since > CODE_LASTS:
                    self._message("The code is old.\nPress X, then\nopen this again")
                    return

    def _confirm_sign_out(self):
        self._offer(["Sign out of", "Tailscale?"],
                    [("No", lambda: self._run("Checking...", "status")),
                     ("Yes", lambda: self._run("Signing out...", "logout"))])

    # Buttons

    def handle_button_event(self, event):
        """Called by the menu for every button. True means that the menu should do nothing more with it."""
        with self._lock:
            if event in (ButtonEvents.UP_PRESS, ButtonEvents.DOWN_PRESS) and self._step == "choice":
                direction = -1 if event == ButtonEvents.UP_PRESS else 1
                self._option = min(max(self._option + direction, 0), len(self._options) - 1)
                self._redraw()
            elif event == ButtonEvents.SELECT_RELEASE and self._step == "choice":
                self._options[self._option][1]()
            elif event == ButtonEvents.SELECT_RELEASE and self._step == "code":
                self._run("Getting a code...", "login", "new")
            elif event == ButtonEvents.CANCEL_RELEASE:
                return False  # let the menu leave this page
        return True

    # Drawing

    def render(self, image):
        draw = ImageDraw.Draw(image)
        small = get_mono_font(10)
        if self._step == "choice":
            self._draw_choice(draw, small, image.width)
        elif self._step == "code":
            self._draw_code(draw, small)
        else:
            lines = self._text.split("\n")
            top = (image.height - 12 * len(lines)) // 2
            for i, line in enumerate(lines):
                draw.text(((image.width - draw.textlength(line, font=small)) // 2, top + 12 * i), line, font=small, fill=1)
        return image

    def _draw_choice(self, draw, font, width):
        for i, line in enumerate(self._lines):
            draw.text((1, 12 * i), line[:COLUMNS], font=font, fill=1)
        draw.line((0, 25, width - 1, 25), fill=1)
        for i, (word, _) in enumerate(self._options):
            chosen = i == self._option
            if chosen:
                draw.rectangle((0, 27 + 12 * i, width - 1, 38 + 12 * i), fill=1)
            draw.text((4, 27 + 12 * i), word, font=font, fill=0 if chosen else 1)
        draw.text((1, 52), "O choose", font=font, fill=1)
        draw.text((width - 1 - draw.textlength("X back", font=font), 52), "X back", font=font, fill=1)

    def _draw_code(self, draw, font):
        try:
            import qrcode
        except ImportError:
            draw.text((1, 20), "python3-qrcode is\nmissing", font=font, fill=1)
            return
        code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=0)
        code.add_data(self._url)
        code.make(fit=True)
        cells = code.get_matrix()
        size = max(1, 62 // len(cells))
        start = (64 - size * len(cells)) // 2
        draw.rectangle((0, 0, 63, 63), fill=1)  # phones want dark squares on a light ground
        for y, row in enumerate(cells):
            for x, dark in enumerate(row):
                if dark:
                    left, top = start + x * size, start + y * size
                    draw.rectangle((left, top, left + size - 1, top + size - 1), fill=0)
        for y, line in ((2, "Scan with"), (14, "your phone"), (38, "O new code"), (50, "X back")):
            draw.text((68, y), line, font=font, fill=1)


class TailscalePage(Component, Enterable):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.icon = self.create_child(Image, image_path=get_image_file_path("menu/tailscale.gif"))
        self.title = self.create_child(Text, text="Tailscale", font_size=13)

    @property
    def enterable_component(self):
        return TailscaleScreen

    def render(self, image):
        left = int(image.width * 0.37)
        return apply_layers(image, [
            layer(self.icon.render, size=(27, 27), pos=(10, 18)),
            layer(self.title.render, size=(image.width - left, 14), pos=(left, 25)),
        ])
'''


changed = {}  # written only when every change has worked


def change(path, changes):
    s = open(package + path).read()
    for old, new in changes:
        assert s.count(old) == 1, (path, old, s.count(old))
        s = s.replace(old, new)
    changed[path] = s


assert "TailscalePage" not in open(package + "pages/root/experimental_menu.py").read(), "already applied"


imported = "from pt_miniscreen.pages.settings.wifi_join import JoinNetworkPage\n"
change("pages/root/experimental_menu.py", [
    (imported, "from pt_miniscreen.pages.settings.tailscale import TailscalePage\n" + imported),
    ("[JoinNetworkPage, BluetoothDevicesPage]", "[JoinNetworkPage, TailscalePage, BluetoothDevicesPage]"),
])
# The screensaver must not cover the code while a phone is being pointed at it.
due = "            if self._keep_update_visible():\n"
change("app.py", [(due, '''            shown = self.root.active_component if self.root is not None else None
            if getattr(shown, "keep_awake", False):
                self.start_screensaver_timer()  # look again later
                return
''' + due)])
for path, text in changed.items():
    open(package + path, "w").write(text)
open(package + "pages/settings/tailscale.py", "w").write(page)

# An animated picture, drawn here: Tailscale's nine dots, the ones of its sign lighting up one after another.
frames = []
for lit in range(5):
    icon = Image.new("1", (27, 27), 0)
    draw = ImageDraw.Draw(icon)
    sign = [(0, 1), (1, 1), (2, 1), (1, 2)]  # column, row
    for column in range(3):
        for row in range(3):
            x, y = 10 * column, 10 * row
            if (column, row) in sign[:lit]:
                draw.ellipse([(x, y), (x + 6, y + 6)], fill=1)
            else:
                draw.rectangle([(x + 2, y + 2), (x + 4, y + 4)], fill=1)
    frames.append(icon)
frames[0].save(package + "images/menu/tailscale.gif", save_all=True, append_images=frames[1:],
               duration=[350, 350, 350, 350, 1400], loop=0)
