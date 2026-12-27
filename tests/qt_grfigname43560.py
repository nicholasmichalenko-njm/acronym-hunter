"""4.356.0 (open item D62: 3): a figure whose new version arrives as ..._v3 shows that file's name on its card, and says that the
file's own number differs from the version kept here. Fictional content."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])
import grmodel as M
from skqt import grfiles as F

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


st = M.new_state("e1", "Kestrel"); M.add_person(st, "Dana Designer", "Designer")
me = "Dana Designer"
pid = M.add_picture(st, "Kestrel_Fig_ConOps_v2.png", "a.png", 10, 10, me)
M.add_version(st, pid, "Kestrel_Fig_ConOps_v3.png", "b.png", 10, 10, me)
panel = F.FilesPanel() if hasattr(F, "FilesPanel") else None
card = lambda n, pid=pid: F.FileCard(panel, st, M.picture(st, pid), 1, n, me)
c = card(2)
check("the card carries the name of the file it shows", c.title.text() == "Kestrel_Fig_ConOps_v3.png", c.title.text())
check("the number kept here stays, and the badge says the file's own", c.badge.text().startswith("v2") and "file's name says v3" in c.badge.toolTip(), c.badge.toolTip())
c = card(1)
check("the earlier version, when shown, has its own name", c.title.text() == "Kestrel_Fig_ConOps_v2.png" and "says v2" in c.badge.toolTip(), (c.title.text(), c.badge.toolTip()))
p2 = M.add_picture(st, "Kestrel Volume II, Figure 4-1.png", "c.png", 10, 10, me)
M.add_version(st, p2, "scan0007.png", "d.png", 10, 10, me)
c = card(2, p2)
check("a new version with another name keeps the figure's own name", c.title.text() == "Kestrel Volume II, Figure 4-1.png", c.title.text())
check("... and nothing is said of a number it doesn't have", "says" not in c.badge.toolTip(), c.badge.toolTip())
p3 = M.add_picture(st, "Kestrel_Org_v1.png", "e.png", 10, 10, me); M.add_version(st, p3, "Kestrel_Org_v2.png", "f.png", 10, 10, me)
check("numbers that agree need no words", card(2, p3).badge.toolTip() == "Pick a version")
print(f"GR FIGURE NAME 43560 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if all(checks) else 1)
