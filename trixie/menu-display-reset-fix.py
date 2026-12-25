# The menu's "Reset Display" item runs "autorandr" and "xset", which are for an X11 desktop. Trixie's desktop is Wayland.
# This makes the item wake the screens and put each connected one back to its preferred resolution.
# Run: sudo python3 menu-display-reset-fix.py "" (or with a package's unpacked folder), then restart pt-miniscreen.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/actions.py"
s = open(p).read()
new = '''

# Trixie: this replaces the function above.
def reset_hdmi_configuration():
    import glob
    import os
    import subprocess

    for socket in glob.glob("/run/user/*/wayland-[0-9]"):
        owner = os.stat(socket)
        env = {"XDG_RUNTIME_DIR": path.dirname(socket), "WAYLAND_DISPLAY": path.basename(socket)}

        def run(*command):
            return subprocess.run(
                command, env=env, user=owner.st_uid, group=owner.st_gid, extra_groups=[],
                capture_output=True, text=True, timeout=10,
            ).stdout

        run("wlopm", "--on", "*")
        for line in run("wlr-randr").splitlines():
            # Screen names start a line; their details are indented. NOOP is the stand-in used with no screen.
            if line and not line[0].isspace() and not line.startswith("NOOP"):
                run("wlr-randr", "--output", line.split()[0], "--on", "--preferred")
'''
assert "wayland-[0-9]" not in s, "already applied"
assert s.count("def reset_hdmi_configuration(") == 1
open(p, "w").write(s + new)
