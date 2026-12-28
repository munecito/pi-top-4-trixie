# Adds the "Join network" page to pi-top's menu: choose a network and enter its password with the four
# buttons, or forget a saved one. The work is done by pitop-wifi (see pitop-wifi.py). menu-bluetooth-page.py, run after this,
# puts the page in the EXPERIMENTAL section.
# On a network with a sign-in page it shows the hotspot's name and password, so that a phone can sign in through the pi-top.
# The menu always leaves a page on the X button, so a small addition to root.py lets a page of ours handle the buttons itself.
import sys
from PIL import Image, ImageDraw
package = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/"

page = r'''import json
import logging
import threading
from subprocess import run

from PIL import ImageDraw

from pt_miniscreen.components.mixins import Enterable
from pt_miniscreen.core.component import Component
from pt_miniscreen.core.components.image import Image
from pt_miniscreen.core.components.text import Text
from pt_miniscreen.core.utils import apply_layers, get_mono_font, layer
from pt_miniscreen.utils import ButtonEvents, get_image_file_path

logger = logging.getLogger(__name__)

HELPER = "/usr/local/bin/pitop-wifi"
COLUMNS = 21  # characters of the small font across the screen
ROWS = 4
AGAIN = {"name": "Search again"}

DONE = "Done"
GROUPS = {
    "abc": "abcdefghijklmnopqrstuvwxyz",
    "ABC": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "123": "0123456789",
    "#+=": " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~",
}
SHORTEST, LONGEST = 8, 63  # what WPA allows

PROBLEMS = {
    "password": "Wrong password",
    "gone": "Network not found",
    "address": "The network gave\nno address",
    "hotspot": "Switch the hotspot\noff first",
    "off": "Wi-Fi is off.\nSwitch it on in\nSettings first",
}


def helper(*command, password=""):
    """Runs pitop-wifi. The password goes through its standard input and is never logged."""
    try:
        done = run([HELPER, *command], input=password + "\n", capture_output=True, text=True, timeout=240)
        return json.loads(done.stdout)
    except Exception as e:
        logger.error(f"pitop-wifi {command[0]} failed: {type(e).__name__}")
        return {"error": "failed"}


class JoinScreen(Component):
    """One screen for all the steps: "wait", "list", "choice", "password" and "message"."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs, initial_state={"drawing": 0})
        self._lock = threading.RLock()
        self._hold = threading.Event()
        self._left = threading.Event()  # set when the menu removes this page
        self._hotspot = None
        self._watch = 0  # counts the sign-in screens, so that only the newest one is watched
        self._networks = []
        self._row = 0
        self._network = None
        self._password = ""
        self._wheel = ("abc", 0)
        self._step = "wait"
        self._text = ""
        self._next = None  # where a message leads: a step, or None to leave the page
        self._busy = False
        self._title = ""
        self._options, self._option = [], 0  # of a choice: pairs of a word and what it does
        self._search()

    def cleanup(self):
        self._left.set()

    def _redraw(self):
        self.state.update({"drawing": self.state["drawing"] + 1})

    def _show(self, text, then):
        self._text, self._next, self._step = text, then, "message"
        self._redraw()

    # Steps

    def _search(self):
        self._text, self._step = "Searching...", "wait"
        self._redraw()
        threading.Thread(target=self._searched, daemon=True).start()

    def _searched(self):
        found = helper("scan")
        with self._lock:
            if "error" in found:
                self._show(PROBLEMS.get(found["error"], "Search failed"), None)
                return
            self._networks, self._row = found["networks"] + [AGAIN], 0
            self._step = "list"
            self._redraw()

    def _choose(self, network):
        if network is AGAIN:
            self._search()
        elif network["connected"]:
            self._network = network
            self._busy = True
            self._text, self._step = "Checking...", "wait"
            self._redraw()
            threading.Thread(target=self._looked, daemon=True).start()
        else:
            if self._network is None or self._network["id"] != network["id"]:
                self._password = ""
            self._network = network
            if network["saved"]:
                options = [("Forget", self._confirm_forget)]
                if network["signal"] is not None:
                    options.insert(0, ("Join", lambda: self._join("")))
                self._offer(network["name"][:COLUMNS], options)
            elif network["kind"] == "open":
                self._join("")
            else:
                self._ask()

    def _looked(self):
        """The connected network was chosen: is there a sign-in page to pass?"""
        result = helper("portal")
        with self._lock:
            self._busy = False
            if result.get("internet") == "portal":
                self._portal(result)
            else:
                self._show("Connected now.\nTo forget it, join\nanother one first", "list")

    def _portal(self, result):
        self._hotspot = result.get("hotspot")
        if not self._hotspot:
            self._show("Sign-in needed,\nbut the hotspot\ndid not start", "list")
        elif result.get("dns"):
            self._show("Switch off first:\n" + "\n".join(result["dns"]) + "\nO to go on", "signin")
        else:
            self._sign_in()

    def _sign_in(self):
        self._step = "signin"
        self._watch += 1
        self._redraw()
        threading.Thread(target=self._wait_for_sign_in, args=(self._watch,), daemon=True).start()

    def _wait_for_sign_in(self, watch):
        """Looks every few seconds whether the sign-in page has been passed."""
        while not self._left.wait(5):  # also while the screensaver covers the page
            result = helper("check")
            with self._lock:
                if self._step != "signin" or watch != self._watch:
                    return
                if result.get("internet") == "open":
                    self._show("Signed in!\nThe pi-top is\nonline", None)
                    return

    def _offer(self, title, options):
        self._title, self._options, self._option = title, options, 0
        self._step = "choice"
        self._redraw()

    def _confirm_forget(self):
        self._offer("Forget this network?", [("No", self._back_to_list), ("Yes", self._forget)])

    def _back_to_list(self):
        self._step = "list"
        self._redraw()

    def _forget(self):
        self._busy = True
        self._text, self._step = "Forgetting...", "wait"
        self._redraw()
        threading.Thread(target=self._forgotten, daemon=True).start()

    def _forgotten(self):
        result = helper("forget", self._network["id"])
        with self._lock:
            self._busy = False
            self._password = ""
            self._show("Could not forget it" if "error" in result else "Forgotten", "search")

    def _ask(self):
        self._wheel = ("abc", len(GROUPS))  # the first letter
        self._step = "password"
        self._redraw()

    def _join(self, password):
        self._busy = True
        self._text, self._step = "Joining\n" + self._network["name"][:COLUMNS] + "\n(up to a minute)", "wait"
        self._redraw()
        threading.Thread(target=self._joined, args=(password,), daemon=True).start()

    def _joined(self, password):
        result = helper("join", self._network["id"], password=password)
        with self._lock:
            self._busy = False
            if "error" not in result:
                self._password = ""
                if result.get("internet") == "portal":
                    self._portal(result)
                    return
                text = "Connected!\n" + self._network["name"][:COLUMNS] + "\n" + result["address"]
                if result.get("internet") == "none":
                    text += "\nNo internet yet"
                elif result.get("hotspot"):
                    text += "\nHotspot on"
                self._show(text, None)
                return
            text = PROBLEMS.get(result["error"], "Could not join")
            if "back" in result:
                text += "\n\nBack on the\nearlier network" if result["back"] else "\n\nNot connected"
            # The typed password stays, so that one wrong character can be corrected.
            self._show(text, "password" if result["error"] == "password" else "list")

    # Buttons

    def handle_button_event(self, event):
        """Called by the menu for every button. True means that the menu should do nothing more with it."""
        if event in (ButtonEvents.UP_PRESS, ButtonEvents.DOWN_PRESS):
            direction = -1 if event == ButtonEvents.UP_PRESS else 1
            self._hold.set()
            self._hold = threading.Event()
            self._move(direction)
            threading.Thread(target=self._repeat, args=(direction, self._hold), daemon=True).start()
        elif event in (ButtonEvents.UP_RELEASE, ButtonEvents.DOWN_RELEASE):
            self._hold.set()
        elif event == ButtonEvents.SELECT_RELEASE:
            self._hold.set()
            with self._lock:
                self._select()
        elif event == ButtonEvents.CANCEL_RELEASE:
            self._hold.set()
            with self._lock:
                return self._cancel()
        return True

    def _repeat(self, direction, released):
        """Keeps moving while up or down is held. The limits are for a release that never arrives."""
        pause = 0.4
        for _ in range(150):
            if released.wait(pause) or not self.active_event.is_set():
                return
            self._move(direction)
            pause = 0.1

    def _move(self, direction):
        with self._lock:
            if self._step == "list":
                self._row = min(max(self._row + direction, 0), len(self._networks) - 1)
            elif self._step == "choice":
                self._option = min(max(self._option + direction, 0), len(self._options) - 1)
            elif self._step == "password":
                group, place = self._wheel
                self._wheel = (group, (place + direction) % len(self._entries(group)))
            else:
                return
            self._redraw()

    def _select(self):
        if self._step == "list":
            self._choose(self._networks[self._row])
        elif self._step == "choice":
            self._options[self._option][1]()
        elif self._step == "password":
            group, place = self._wheel
            entry = self._entries(group)[place]
            if entry == DONE:
                if len(self._password) < SHORTEST:
                    self._show(f"A password has\n{SHORTEST} characters\nor more", "password")
                else:
                    self._join(self._password)
                return
            if entry in GROUPS:
                self._wheel = (entry, len(GROUPS))
            elif len(self._password) < LONGEST:
                self._password += entry
            self._redraw()
        elif self._step == "message" and self._next:
            self._leave_message()

    def _cancel(self):
        """Returns False to let the menu leave this page."""
        if self._step == "wait":
            return self._busy  # not in the middle of a join
        if self._step == "message" and self._next:
            self._leave_message()
            return True
        if self._step == "choice":
            self._back_to_list()
            return True
        if self._step == "password":
            if self._password:
                self._password = self._password[:-1]
            else:
                self._step = "list"
            self._redraw()
            return True
        return False

    def _leave_message(self):
        if self._next == "signin":
            self._sign_in()
        elif self._next == "password":
            self._ask()
        elif self._next == "search":
            self._search()
        else:
            self._step = self._next
            self._redraw()

    # Drawing

    @staticmethod
    def _entries(group):
        return [DONE] + [name for name in GROUPS if name != group] + list(GROUPS[group])

    def render(self, image):
        draw = ImageDraw.Draw(image)
        small = get_mono_font(10)
        if self._step == "list":
            self._draw_list(draw, small, image.width)
        elif self._step == "choice":
            self._draw_choice(draw, small, image.width)
        elif self._step == "password":
            self._draw_password(draw, small, image.width)
        elif self._step == "signin":
            self._draw_sign_in(draw, small, image.width)
        else:
            lines = self._text.split("\n")
            top = (image.height - 12 * len(lines)) // 2
            for i, line in enumerate(lines):
                draw.text(((image.width - draw.textlength(line, font=small)) // 2, top + 12 * i), line, font=small, fill=1)
        return image

    def _draw_list(self, draw, font, width):
        first = min(max(self._row - 1, 0), max(len(self._networks) - ROWS, 0))
        for i, network in enumerate(self._networks[first:first + ROWS]):
            chosen = first + i == self._row
            if chosen:
                draw.rectangle((0, 12 * i, width - 1, 12 * i + 11), fill=1)
            draw.text((1, 12 * i), network["name"][:COLUMNS], font=font, fill=0 if chosen else 1)
        draw.line((0, 49, width - 1, 49), fill=1)
        network = self._networks[self._row]
        if network is not AGAIN:
            kind = ("connected" if network["connected"] else "saved" if network["saved"]
                    else "open" if network["kind"] == "open" else "password")
            place = "out of reach" if network["signal"] is None else f"signal {network['signal']}"
            draw.text((1, 50), f"{kind}, {place}", font=font, fill=1)

    def _draw_choice(self, draw, font, width):
        draw.text((1, 0), self._title, font=font, fill=1)
        draw.line((0, 13, width - 1, 13), fill=1)
        for i, (word, _) in enumerate(self._options):
            chosen = i == self._option
            if chosen:
                draw.rectangle((0, 18 + 14 * i, width - 1, 31 + 14 * i), fill=1)
            draw.text((4, 19 + 14 * i), word, font=font, fill=0 if chosen else 1)
        draw.text((1, 50), "O choose", font=font, fill=1)
        draw.text((width - 1 - draw.textlength("X back", font=font), 50), "X back", font=font, fill=1)

    def _draw_sign_in(self, draw, font, width):
        lines = ["Sign in on a phone:", self._hotspot["name"][:COLUMNS], "pw " + self._hotspot["password"], "open neverssl.com"]
        for i, line in enumerate(lines):
            draw.text((1, 12 * i), line, font=font, fill=1)
        draw.text((width - 1 - draw.textlength("X leave", font=font), 52), "X leave", font=font, fill=1)

    def _draw_password(self, draw, font, width):
        draw.text((1, 0), self._network["name"][:COLUMNS], font=font, fill=1)
        draw.line((0, 13, width - 1, 13), fill=1)
        typed = self._password.replace(" ", "\u00b7")[-(COLUMNS - 1):]
        draw.text((1, 17), typed, font=font, fill=1)
        cursor = 2 + draw.textlength(typed, font=font)
        draw.line((cursor, 17, cursor, 27), fill=1)

        # The wheel: the chosen entry in the middle, its neighbours on both sides.
        big = get_mono_font(13)
        group, place = self._wheel
        entries = self._entries(group)

        def label(offset):
            entry = entries[(place + offset) % len(entries)]
            return "space" if entry == " " else entry

        middle = draw.textlength(label(0), font=big)
        left, right = (width - middle) // 2, (width + middle) // 2
        draw.rectangle((left - 3, 31, right + 2, 47), fill=1)
        draw.text((left, 31), label(0), font=big, fill=0)
        for direction in (-1, 1):
            edge, offset = (left - 3 if direction < 0 else right + 3), direction
            while 0 < edge < width and abs(offset) < len(entries):
                size = draw.textlength(label(offset), font=big)
                draw.text((edge - 6 - size if direction < 0 else edge + 6, 31), label(offset), font=big, fill=1)
                edge += direction * (6 + size)
                offset += direction

        chosen = entries[place]
        action = "join" if chosen == DONE else "switch" if chosen in GROUPS else "add"
        draw.text((1, 50), f"O {action}", font=font, fill=1)
        back = "X delete" if self._password else "X back"
        draw.text((width - 1 - draw.textlength(back, font=font), 50), back, font=font, fill=1)


class JoinNetworkPage(Component, Enterable):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.icon = self.create_child(Image, image_path=get_image_file_path("menu/join-network.gif"))
        self.top = self.create_child(Text, text="Join", font_size=14)
        self.bottom = self.create_child(Text, text="network", font_size=14)

    @property
    def enterable_component(self):
        return JoinScreen

    def render(self, image):
        left = int(image.width * 0.37)
        return apply_layers(image, [
            layer(self.icon.render, size=(27, 27), pos=(10, 18)),
            layer(self.top.render, size=(image.width - left, 14), pos=(left, 17)),
            layer(self.bottom.render, size=(image.width - left, 14), pos=(left, 33)),
        ])
'''


def change(path, changes):
    s = open(package + path).read()
    for old, new in changes:
        assert s.count(old) == 1, (path, old, s.count(old))
        s = s.replace(old, new)
    open(package + path, "w").write(s)


leave = "            if button_event == ButtonEvents.CANCEL_RELEASE and self.can_exit:\n"
assert "handle_button_event" not in open(package + "root.py").read(), "already applied"
change("root.py", [(leave, '''            own_handler = getattr(self.active_component, "handle_button_event", None)
            if callable(own_handler) and own_handler(button_event):
                return

''' + leave)])
open(package + "pages/settings/wifi_join.py", "w").write(page)

# An animated picture, drawn here: the Wi-Fi sign, lighting up from the dot outwards.
frames = []
for waves in range(4):
    icon = Image.new("1", (27, 27), 0)
    draw = ImageDraw.Draw(icon)
    draw.ellipse([(11, 20), (15, 24)], fill=1)
    for radius in (8, 13, 18)[:waves]:
        draw.arc([(13 - radius, 22 - radius), (13 + radius, 22 + radius)], 225, 315, fill=1, width=3)
    frames.append(icon)
frames[0].save(package + "images/menu/join-network.gif", save_all=True, append_images=frames[1:], duration=400, loop=0)
