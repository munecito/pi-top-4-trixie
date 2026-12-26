# On Trixie only one program can hold a pin. pi-top's menu held the screen's data/command pin (GPIO17) all the time, so no game or other
# program could use the screen. This holds the pin only during each write, and waits up to 2 seconds if another program is writing.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/pitop/miniscreen/oled/core/contrib/luma/core/interface/serial.py"
s = open(p).read()
for old, new in [
("import errno\nfrom time import sleep\n", "import errno\nimport logging\nfrom contextlib import contextmanager\nfrom threading import RLock\nfrom time import monotonic, sleep\n"),
('        self._DC = self._configure(kwargs.get("DC"))\n', '        self._DC = kwargs.get("DC")\n        self._DC_lock = RLock()\n'),
("    def command(self, *cmd):\n", '''    @contextmanager
    def _hold_DC(self, level):
        """Hold the data/command pin at this level, only while writing."""
        if not self._DC:
            yield
            return
        with self._DC_lock:
            give_up = monotonic() + 2
            while True:
                try:
                    GPIO.setup(self._DC, GPIO.OUT, initial=level)
                    break
                except Exception:
                    if monotonic() > give_up:
                        raise
                    sleep(0.001)
            try:
                yield
            finally:
                try:
                    GPIO.cleanup(self._DC)
                except Exception as e:  # seen once: "GPIO busy"; the next write claims the pin again
                    logging.getLogger(__name__).warning(f"Screen pin not released: {e}")

    def command(self, *cmd):
'''),
("""        if self._DC:
            GPIO.output(self._DC, self._cmd_mode)

        self._write_bytes(list(cmd))
""", """        with self._hold_DC(self._cmd_mode):
            self._write_bytes(list(cmd))
"""),
("""        if self._DC:
            GPIO.output(self._DC, self._data_mode)

        i = 0
        n = len(data)
        tx_sz = self._transfer_size
        while i < n:
            self._write_bytes(data[i : i + tx_sz])
            i += tx_sz
""", """        i = 0
        n = len(data)
        tx_sz = self._transfer_size
        with self._hold_DC(self._data_mode):
            while i < n:
                self._write_bytes(data[i : i + tx_sz])
                i += tx_sz
"""),
("for pin in [self._SCLK, self._SDA, self._CE, self._DC, self._RST]", "for pin in [self._SCLK, self._SDA, self._CE, self._RST]"),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(p, "w").write(s)
