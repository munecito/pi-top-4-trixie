# Pillow 10 removed textsize() and multiline_textsize(). The same size comes from the bottom right corner of the text box at (0, 0).
import re, sys
base = sys.argv[1] + "/usr/lib/python3/dist-packages/pitop/miniscreen/oled/"
def fix(name, changes):
    s = open(base + name).read()
    for old, new in changes:
        s, n = re.subn(old, new, s, flags=re.S)
        assert n == 1, (name, old, n)
    open(base + name, "w").write(s)
fix("assistant.py", [(r"return PIL\.ImageDraw\.Draw\(self\.empty_image\)\.textsize\(\n(\s+)", r"return PIL.ImageDraw.Draw(self.empty_image).multiline_textbbox(\n\1(0, 0),\n\1"),
                     (r"(spacing=spacing,\n\s+\))(\n\n\s+remaining = )", r"\1[2:]\2")])
def canvas(s):
    out, n = re.subn(r"return self\.__draw\.(?:multiline_)?textsize\((.*?)\n(\s+)\)", lambda m: "return self.__draw.multiline_textbbox(\n" + m[2] + "    (0, 0)," + m[1] + "\n" + m[2] + ")[2:]", s, flags=re.S)
    assert n == 2, n
    return out
p = base + "core/canvas.py"; s = canvas(open(p).read()); open(p, "w").write(s)
