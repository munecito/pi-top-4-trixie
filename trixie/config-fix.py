# pi-topd can drop parts of /boot/firmware/config.txt when it saves it: an empty last "[all]" heading, so that lines added later count
# only for a Pi 5, or the first of two equal sections. This is the fix proposed in https://github.com/pi-top/pi-topd/issues/224.
import sys
p = sys.argv[1] + "/usr/lib/python3/dist-packages/pitopd/config_parser.py"
s = open(p).read()
for old, new in [
    ('''                if line[1:-1] == "all" or section_name != line[1:-1]:
                    self.add(section)
                    section_name = line[1:-1]
''', '''                self.add(section)
                section_name = line[1:-1]
'''),
    ('''            section.settings.append(line)
            if i == len(lines) - 1:
                self.add(section)
''', '''            section.settings.append(line)
        self.add(section)
'''),
]:
    assert s.count(old) == 1, (old, s.count(old))
    s = s.replace(old, new)
open(p, "w").write(s)
