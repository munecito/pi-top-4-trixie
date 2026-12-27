# pi-top's menu reads the state of a switch in the background. If that read fails once, the page stays on "processing" and ignores
# the button, or the program that refreshes it ends. This shows the "unknown" picture instead, and the page stays usable.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/pt_miniscreen/components/action_page.py"
s = open(p).read()
old = '''    def _update_action_state(self):
        self.state.update({"action_state": self._calculate_action_state()})
'''
new = '''    def _update_action_state(self):
        try:
            action_state = self._calculate_action_state()
        except Exception as e:
            logger.error(f"{self} failed to read its state: {e}")
            action_state = ActionState.UNKNOWN
        self.state.update({"action_state": action_state})
'''
assert s.count(old) == 1, (old, s.count(old))
open(p, "w").write(s.replace(old, new))
