# Adds a "Fan" item to the Settings page of pi-top's menu: Auto, Medium, High. Each press goes to the next one. Medium and High run
# pitop-fan-floor@<speed> (see fan-floor.py). The menu runs as root. Run after menu-bluetooth-toggle.py or alone.
import sys
pages = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/pages/"

page = '''from subprocess import run

from pt_miniscreen.components.action_page import ActionPage

LEVELS = (("Auto", None), ("Medium", 4), ("High", 7))


def get_fan_level():
    for name, speed in LEVELS[1:]:
        if run(["systemctl", "is-active", "--quiet", f"pitop-fan-floor@{speed}"], timeout=10).returncode == 0:
            return name
    return "Auto"


def next_fan_level():
    names = [name for name, _ in LEVELS]
    speed = LEVELS[(names.index(get_fan_level()) + 1) % len(LEVELS)][1]
    run(["systemctl", "stop", "pitop-fan-floor@*"], check=True, timeout=15)
    if speed:
        run(["systemctl", "start", f"pitop-fan-floor@{speed}"], check=True, timeout=15)


class FanTogglePage(ActionPage):
    def __init__(self, **kwargs):
        super().__init__(text="Fan", font_size=12, action=next_fan_level, get_enabled_state=self._shown_state, **kwargs)

    def _shown_state(self):
        level = get_fan_level()
        self.text_component.state.update({"text": "Fan " + level})
        return "Disabled" if level == "Auto" else "Enabled"
'''

menu = pages + "root/settings_menu.py"
s = open(menu).read()
assert "FanTogglePage" not in s, "already applied"
for old, new in [
    ("from pt_miniscreen.utils import get_image_file_path\n",
     "from pt_miniscreen.pages.settings.fan_toggle import FanTogglePage\n"
     "from pt_miniscreen.utils import get_image_file_path\n"),
    ("            DisplayResetPage,\n", "            FanTogglePage,\n            DisplayResetPage,\n"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(pages + "settings/fan_toggle.py", "w").write(page)
open(menu, "w").write(s)
