# Shows a message on the small screen and writes each button press to a log. Stops after 20 minutes.
import time
from datetime import datetime
from pitop.miniscreen import Miniscreen
log = open("/home/pi/pitop-work/buttons.log", "a", buffering=1)
def note(t): log.write(datetime.now().strftime("%H:%M:%S ") + t + "\n")
ms = Miniscreen(); seen = []
def show():
    ms.display_multiline_text("Trixie works!\nPress all 4\n" + (" ".join(seen) or "buttons"), font_size=16)
def press(name):
    def f():
        note(name)
        if name not in seen: seen.append(name)
        show()
    return f
ms.up_button.when_pressed = press("UP"); ms.down_button.when_pressed = press("DOWN")
ms.select_button.when_pressed = press("OK"); ms.cancel_button.when_pressed = press("X")
show(); note("READY, screen %sx%s" % ms.size)
time.sleep(1200); note("END")
