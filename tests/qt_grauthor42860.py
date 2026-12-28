"""4.286.0 (GI-B, claude/stationkeeper-roles-direction.md; his words 2026-12-21 17:33 MT: the separate review app is
"just the author edition ... it doesn't give them the option to change their type of user"): Graphics_Review_Authors_<ver>.zip
is the Author edition. Everyone using it is an Author: no Edit roles, no People and roles, Reviewing as never switches to
a Designer, someone who had made themselves Designer is an Author again; marking up, comments, thumbs-up and decisions
work; resolving a thread and uploading a new version do not; the same Review Pack goes both ways."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
import grmodel as M, grstore
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import graphicsreview_main as GM
from skqt.grwin import ReviewWindow
from skqt import gredition as GE

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
app = QApplication([]); GM.dark(app)


def picture(name, color):
    img = QImage(160, 100, QImage.Format_ARGB32); img.fill(QColor(color))
    p = os.path.join(tmp, name); img.save(p)
    return p


# the designer's side (as Stationkeeper's page holds it) makes v1 with a mark and sends a pack
dstore = grstore.Store(os.path.join(tmp, "designer")); dstore.set_me("R. Diaz")
dw = ReviewWindow(dstore, "", edition="app", me="R. Diaz", designer=True)
dw.upload([picture("kestrel_bus.png", "#1f5fad")]); pid = dw.pid
dw.drawn("box", [10, 10, 30, 20]); dmid = dw.version()["marks"][0]["id"]
dw.bus.post.emit(dmid, "Is the bus label right?")
os.makedirs(os.path.join(tmp, "to_author"))
pack = dw.export_packs(os.path.join(tmp, "to_author"), [dw.eid])[0]

# an author who once made themselves a Designer in the old two-sided zip
astore = grstore.Store(os.path.join(tmp, "author")); astore.set_me("M. Chen")
old = astore.load(astore.current()); M.add_person(old, "M. Chen", "Designer"); astore.save(astore.current(), old)
aw = ReviewWindow(astore, "", edition="author")
check("someone who had made themselves a Designer is an Author in this edition", M.role_of(aw.st, "M. Chen") == "Author")
menus = {a.text(): a.menu() for a in aw.menuBar().actions() if a.menu()}
check("no Edit roles in File, no People and roles in Edit", "Edit roles..." not in [a.text() for a in menus["File"].actions()]
      and "People and roles..." not in [a.text() for a in menus["Edit"].actions()])
aw.open_pack(pack); app.processEvents()
check("the designer's Review Pack opens here", aw.pid == pid and aw.version()["marks"][0]["comments"][0]["text"] == "Is the bus label right?")
aw.person_menu.aboutToShow.emit(); app.processEvents()
texts = [a.text() for a in aw.person_menu.actions()]
check("Reviewing as lists no Designer to switch to, and no People and roles", not any("R. Diaz" in t for t in texts)
      and "People and roles..." not in texts and "Add a person..." in texts, texts)
aw.switch_person("R. Diaz")
check("... switching to a Designer by name is refused", aw.me == "M. Chen")
check("Help says how an author works and where the designer works", "Stationkeeper" in aw.help_text and "New effort" in aw.help_text)
aw.drawn("arrow", [5, 5, 60, 40]); amid = aw.version()["marks"][-1]["id"]
aw.bus.post.emit(amid, "Arrow points at the wrong box")
aw.bus.ack.emit(dmid, aw.version()["marks"][0]["comments"][0]["id"])
aw.decide(M.WITH_CHANGES)
v = aw.version()
check("an author marks up, comments, gives a thumbs-up and decides", len(v["marks"]) == 2 and v["marks"][1]["comments"][0]["text"]
      == "Arrow points at the wrong box" and "M. Chen" in v["marks"][0]["comments"][0]["acks"]
      and v["decisions"].get("M. Chen") == M.WITH_CHANGES)
aw.undo_decision(pid)
aw.bus.resolve.emit(dmid); app.processEvents()
check("... but does not resolve a thread", not M.is_resolved(aw.version()["marks"][0]) and "Designer" in aw.statusBar().currentMessage())
aw.upload_version(pid, picture("kestrel_bus_v2.png", "#2b8a3e")); app.processEvents()
check("... nor upload a new version, and the card does not offer it", M.newest(M.picture(aw.st, pid))["n"] == 1
      and not aw.files.card_of[pid].upload.isVisibleTo(aw) and "Designer" in aw.statusBar().currentMessage())
try:
    M.replace_file(aw.st, pid, "x.png", "x.png", 10, 10, "M. Chen", True); swapped = True
except M.NotAllowed:
    swapped = False
labels = [a.text() for a in aw.files.card_of[pid]._card_menu(aw.st, M.picture(aw.st, pid), aw.version(), aw.version(), aw.me).actions()]
check("... nor replace the designer's file, and the card does not offer it", not swapped
      and not any(t.startswith("Replace") or t.startswith("Revert") for t in labels), labels)
aw.upload([picture("author_sketch.png", "#e03131")])
labels = [a.text() for a in aw.files.card_of[aw.pid]._card_menu(aw.st, M.picture(aw.st, aw.pid), aw.version(), aw.version(), aw.me).actions()]
check("... but replaces the file of a picture they uploaded themselves", any(t.startswith("Replace v1") for t in labels), labels)
try:
    M.revert(aw.st, pid, 1, "M. Chen", True); reverted = True
except M.NotAllowed:
    reverted = False
check("... and never reverts to an earlier version (a Designer's step)", not reverted)
aw.pick_picture(pid)
os.makedirs(os.path.join(tmp, "back"))
back = aw.export_packs(os.path.join(tmp, "back"), [aw.eid])[0]
dw.open_pack(back); app.processEvents()
check("the author's pack opens on the picture they added (4.360.0, GR-Q2)", M.picture(dw.st, dw.pid)["name"] == "author_sketch.png")
dw.pick_picture(pid); app.processEvents()
check("the author's pack comes back to the designer's side", any(c["text"] == "Arrow points at the wrong box"
      for m in dw.version()["marks"] for c in m["comments"]) and M.role_of(dw.st, "M. Chen") == "Author")
dw.bus.resolve.emit(dmid); app.processEvents()
dw.upload_version(pid, picture("kestrel_bus_v2.png", "#2b8a3e")); app.processEvents()
check("... where the designer resolves and uploads v2", M.is_resolved(M.version(dw.st, pid, 1)["marks"][0])
      and M.newest(M.picture(dw.st, pid))["n"] == 2)
report = os.path.join(tmp, "selftest.txt")
GM.selftest(app, report)
check("the program's own self test passes as the Author edition", open(report).read().startswith("REVIEW SELFTEST PASS"),
      open(report).read())
check("the Author edition is the program's start (graphicsreview_main)", 'edition="author"' in open(GM.__file__).read())

n = sum(checks)
print(f"QT GRAPHICS REVIEW AUTHOR EDITION 4.286.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
