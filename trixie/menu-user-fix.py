# pi-top's menu starts its projects (Hello, Pong) as the user of the desktop. Without a desktop there is none, and they stop with an error.
# This falls back to the first normal user (number 1000). LG_WD gives lgpio a folder where that user can write.
# Pong asks for the full pi-top Python package, but needs only the part that is installed.
import sys
base = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/pages/root/projects/"
def fix(name, changes):
    s = open(base + name).read()
    for old, new in changes:
        assert s.count(old) == 1, (name, old, s.count(old))
        s = s.replace(old, new)
    open(base + name, "w").write(s)
fallback = "(get_user_using_first_display() or getpwuid(1000).pw_name)"
fix("project.py", [("from queue import Queue\n", "from pwd import getpwuid\nfrom queue import Queue\n"),
                   ("user = get_user_using_first_display()\n", "user = " + fallback + "\n"),
                   ("        first_display = get_first_display()\n", "        env.setdefault(\"LG_WD\", \"/tmp\")\n\n        first_display = get_first_display()\n")])
fix("utils.py", [("from pathlib import Path\n", "from pathlib import Path\nfrom pwd import getpwuid\n"),
                 ("user=get_user_using_first_display()", "user=" + fallback)])
base = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/demo_projects/"
fix("pi_top_4/pong_game/pong.py", [("from pitop import Pitop\n", "from pitop.system.pitop import Pitop\n")])
