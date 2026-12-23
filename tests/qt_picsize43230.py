"""4.323.0 (GV-1, 4): how large a picture's text is when printed (picsize.py), estimated from its letters' ink."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"
import picsize as PS
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([])
STD = {"variables": {"paper": "Letter", "margin_left": 1, "margin_right": 1, "margin_top": 1, "margin_bottom": 1},
       "graphics": {"min_text_pt": 8}}
W = PS.widths(STD)
check("the widths come from the effort's page", (W["full"][0], W["half"][0], W["turned"][0]) == (6.5, 3.25, 9.0), W)
check("... in the effort's paper", PS.widths({"variables": {"paper": "Tabloid"}})["full"][0] == 9.0)
check("a tall picture is held to the page's height", PS.printed_width(STD, "full", 1000, 2000) == 4.5
      and PS.printed_width(STD, "full", 2000, 1000) == 6.5)

# text drawn at a known size on a picture 1950 px wide: 300 px an inch at 6.5 in
IM = QImage(1950, 1000, QImage.Format_RGB32); IM.fill(Qt.white)
p = QPainter(IM); rows, y = [], 20
WORDS = ["Launch Site", "ONE CAP LINE", "range 4.5", "a sea oar", "gypsy page"]
for pt in (6, 8, 12):
    for words in WORDS:
        f = QFont("DejaVu Sans"); f.setPixelSize(round(pt / 72 * 300)); p.setFont(f)
        m = p.fontMetrics()
        p.drawText(30, y + m.ascent(), words)
        rows.append((pt, ((25, y, 35 + m.horizontalAdvance(words), y + m.height()), words, 0.9, "read")))
        y += m.height() + 14
p.end()
lines = PS.measure(IM, [r for _pt, r in rows])
got = [(pt, r[1], round(PS.points(ln, 300), 1)) for (pt, r), ln in zip(rows, lines)]
check("each line's size is found within an eighth", len(got) == 15 and all(abs(g - pt) <= pt / 8 for pt, _w, g in got), got)
low = PS.small(lines, 300, 8)
check("only the lines under 8 pt are named", {s["text"] for s in low if s["pt"] < 7} == set(WORDS) and all(s["pt"] < 8 for s in low), low)
check("... none at 12 pt", len(low) <= 10)
check("half the width is half the size", abs(PS.points(lines[0], 600) - PS.points(lines[0], 300) / 2) < .01)
s = {"pt": 6.2, "eye": False}
check("the tip says the size, the width and the limit", PS.tip(s, 6.5, 8) == "About 6 pt when printed 6.5 in wide; the smallest allowed is 8 pt", PS.tip(s, 6.5, 8))
check("... and within 1 pt says to check by eye", PS.small([dict(lines[0], em=7.6 / 72 * 300)], 300, 8)[0]["eye"]
      and PS.tip({"pt": 7.6, "eye": True}, 6.5, 8) == "About 7.5 pt when printed 6.5 in wide; the smallest allowed is 8 pt. Check by eye.")
twice = PS.measure(IM, [rows[0][1], rows[0][1][:3] + ("lines removed",), ((0, 0, 5, 5), "x", .9, "read"), rows[1][1][:2] + (0.2, "read")])
check("a line read by two passes counts once; one letter, or a doubtful reading, is left out", len(twice) == 1, twice)
check("no smallest size set: nothing is small", PS.small(lines, 300, 0) == [])

n = sum(checks)
print(f"QT PICTURE TEXT SIZE 4.323.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
