# The menu's "Bluetooth Encrypted GATT" item restarts Further after changing the setting, which also starts Further when it is
# switched off. Further has no password, so this restarts it only when it is already running.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/actions.py"
s = open(p).read()
old = 'run_command("sudo systemctl restart further-link.service", timeout=10)'
assert s.count(old) == 1, (old, s.count(old))
open(p, "w").write(s.replace(old, old.replace(" restart ", " try-restart ")))
