# Runs one of the menu's own projects the way the menu does. Use: sudo python3 menu-games-test.py hello   (or pong_game)
import logging, sys, threading
from pt_miniscreen.pages.root.projects.config import ProjectConfig
from pt_miniscreen.pages.root.projects.project import Project
from pt_miniscreen.pages.root.projects.utils import PACKAGE_DIRECTORY
logging.basicConfig(level=logging.INFO)
with Project(ProjectConfig.from_file(f"{PACKAGE_DIRECTORY}/demo_projects/pi_top_4/{sys.argv[1]}/project.cfg")) as p:
    p.run(); threading.Timer(50, p.stop).start(); print("runs as:", open(f"/proc/{p.process.pid}/status").read().split("Uid:")[1].split()[0])
    p.wait(); print("finished without error"); p.cleanup()
import os; sys.stdout.flush(); os._exit(0)
