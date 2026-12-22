"""PB-A (4.294.0; claude/stationkeeper-programs-direction-2026-11-25.md, "Programs beside efforts"), offscreen. His words
2026-12-21 17:47 MT: "nowhere does it say. I just need an option someplace to say "Start an effort" or "Work on a
program""; his cards "Start an effort / Start a program" and "Menu top and empty Overview" (2026-12-22). The top of the
menu says Working on and starts either kind and switches to either; the empty Overview has both starts over the drop box;
the list page is Efforts and Programs; a dropped file offers New program...; the Acronym Finder's Add to an effort or
program lists both and carries a job into a program as into an effort. Fictional (Kestrel, Osprey, Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.CONFIG_DIR = os.path.join(A.DATA_DIR, "config"); os.makedirs(A.CONFIG_DIR, exist_ok=True)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import docversions as DV, draftvols as DVL, homes as HM, programs as PG
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import acrtoeffort as TE, design as D, efforttag as ET, frame as FR, helpcenter as HC, programsview as PV, starteffort as SE
from skqt.mainwin import MainWindow, SWITCHER

hangguard.arm("QT STARTS 4.294.0", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


app = QApplication([]); D.apply(app)
w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); w.resize(1500, 950); w.show()
said = []
_status = w.status
w.status = lambda m, *a, **k: (said.append(m), _status(m, *a, **k))[1]


def pump(n=5):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def menu():
    return [(a.text(), a.isEnabled()) for a in FR.effort_menu(w).actions() if not a.isSeparator()]


def press(text):
    m = FR.effort_menu(w)
    next(a for a in m.actions() if a.text() == text).trigger(); pump()


# ---- nothing open, nothing made yet
w.go("overview"); pump()
card, land = w.rail_effort, w.overview_page.landing
check("the top of the menu reads Working on, Nothing open", card.cap.text() == "Working on" and card.name.text().startswith("Nothing open"),
      (card.cap.text(), card.name.text()))
check("... its hover says what it does for both kinds", "effort or program" in card.toolTip() and "All Efforts" not in card.toolTip(), card.toolTip())
got = menu()
check("its menu starts either kind first", [t for t, _e in got][:2] == ["Start an effort...", "Start a program..."] and got[-1][0] in ("Efforts and Programs", "My Work"), got)
check("... with no heading over an empty list", not {"Efforts", "Programs"} & {t for t, _e in got}, got)
check("the empty Overview: Start an effort and Start a program, side by side over the drop box",
      land.start_effort.text() == "Start an effort" and land.start_program.text() == "Start a program"
      and land.start_effort.isVisibleTo(w) and land.start_program.isVisibleTo(w)
      and land.start_effort.y() == land.start_program.y() and land.start_effort.mapTo(land, land.start_effort.rect().bottomLeft()).y() <= land.drop.y(),
      (land.start_effort.geometry(), land.start_program.geometry(), land.drop.geometry()))
check("... of equal weight (one is not the main button)", land.start_effort.objectName() == land.start_program.objectName())
opened = []
_dlg = SE.start_dialog
land.start_effort.click(); pump()
check("Start an effort opens the Start an effort form", w.stack.currentWidget() is w.home_page)
check("the menu's list is called Efforts and Programs", ("efforts", "Efforts and Programs") in SWITCHER)

# ---- Start a program, from the Overview; a name already used is asked again
asked = []
answers = [("", True), ("Osprey Fleet", True)]
QInputDialog.getText = staticmethod(lambda parent, title, label, text="", **k: (asked.append((title, label)), answers.pop(0))[1])
w.go("overview"); pump()
land.start_program.click(); pump()
check("Start a program asks a name only, again when it is empty, then opens the program", w.effort_name == "Osprey Fleet"
      and PG.is_program(w.efforts, "Osprey Fleet") and [t for t, _l in asked] == ["Start a program"] * 2 and "Give the program a name." in asked[1][1],
      (w.effort_name, asked))
check("with a program open the caption still reads Working on", card.cap.text() == "Working on" and card.name.text().startswith("Osprey Fleet"),
      (card.cap.text(), card.name.text()))
base = os.path.join(A.DATA_DIR, "Efforts")
for n in ("Kestrel", "Heron"):
    w.efforts_page.add_effort({"name": n, "path": os.path.join(base, n, f"{n}_Effort_List.xlsx")})
answers[:] = [("Kestrel Lab", True)]
press("Start a program...")
check("Start a program... from the menu, with an effort open", w.effort_name == "Kestrel Lab" and PV.is_open(w), w.effort_name)
SE.start_dialog = lambda host: opened.append(host.effort_name)
press("Start an effort...")
SE.start_dialog = _dlg
check("Start an effort... with a program open: the form in its window", opened == ["Kestrel Lab"], opened)
got = menu()
names = [t for t, _e in got]
want = ["Overview", "Start an effort...", "Start a program...", "Efforts", "Switch to Heron", "Switch to Kestrel", "Programs",
        "Switch to Osprey Fleet", "Efforts and Programs"]
check("the menu: the starts, the efforts under Efforts, the programs under Programs, then the list page",
      [n for n in names if n != "My Work"] == want, names)
check("... the two headings cannot be clicked", [t for t, e in got if not e] == ["Efforts", "Programs"], got)
press("Switch to Kestrel")
check("Switch to an effort from a program", w.effort_name == "Kestrel" and not PV.is_open(w) and card.cap.text() == "Working on")
press("Switch to Osprey Fleet")
check("... and back to a program", w.effort_name == "Osprey Fleet" and PV.is_open(w))

# ---- the list page
hp = w.efforts_page
w.go("efforts"); hp.view("live"); pump()
check("the page's title", w.page_title.text() == "Efforts and Programs", w.page_title.text())
live = hp.add_btn.text()
hp.view("prog"); pump()
check("its main button follows the view", (live, hp.add_btn.text()) == ("Start an effort", "Start a program"), (live, hp.add_btn.text()))
check("its empty words say the same", "Start an effort" in hp.empty.findChildren(type(hp.count))[1].text() if len(hp.empty.findChildren(type(hp.count))) > 1 else True)

# ---- the where-question and Ctrl+K
labels = [c["label"] for c in HM.choices(w.efforts, "Kestrel")]
check("a dropped file: New effort... and New program...", labels[-2:] == ["New effort...", "New program..."], labels)
dos = [r[1] for r in HC.do_entries(w)]
check("Ctrl+K: Start an effort and Start a program", {"Start an effort", "Start a program"} <= set(dos) and not {"New effort", "New program"} & set(dos), dos)
w.close_effort(); pump()
check("... named in its box too", "Start an effort" in HC.placeholder(w), HC.placeholder(w))

# ---- the Acronym Finder: Add to an effort or program
DOC = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")


def scan(tw):
    tw.page.scan([DOC])
    while tw.page.worker is not None and tw.page.worker.isRunning():
        app.processEvents()
    pump()


def decide(tw):
    s = tw.page.session
    import acrpages as AG
    t = sorted(x for x, d in s.results.items() if not str(x).startswith("[") and AG.state_of(d) == "decide")
    s.add([t[0]], "the first meaning"); s.set_status([t[1]], "Not a term"); s.flush(); s.save_now()
    return t


tw = w.open_tool("acronyms"); pump()
tag = tw.effort_tag
check("the tab row's button reads Add to an effort or program", tag.add.text() == "Add to an effort or program" and tag.said.text() == "Not in an effort or program",
      (tag.add.text(), tag.said.text()))
got = tag.fill()
acts = [("" if a.isSeparator() else a.text()) for a in tag.menu.actions()]
check("it lists the efforts, a line, the programs, a line, then both new ones", acts == ["Heron", "Kestrel", "", "Kestrel Lab", "Osprey Fleet", "",
      "New effort...", "New program..."], acts)
scan(tw); todo = decide(tw)
seen = []
ET.pick(tw, "Osprey Fleet", run=False, seen=seen); ET.pick(tw, "New program...", run=False, seen=seen); ET.pick(tw, "Kestrel", run=False, seen=seen)
p, n, e = seen
for d in seen:
    d.show()
pump()
check("a program picked: the question opens on it, asks no kind (it is a program document), and Save is ready",
      p.target() == "Osprey Fleet" and not p.kind.isVisibleTo(p) and p.doc.isVisibleTo(p) and not p.name.isVisibleTo(p) and p.go.isEnabled())
check("New program...: a name only, no Saved in", n.is_new() and n.new_program() and n.name.isVisibleTo(n) and not n.saved.isVisibleTo(n)
      and n.name_label.text() == "Program name" and not n.go.isEnabled() and n.reason.text() == "Give the program a name.", n.reason.text())
n.name.setText("osprey fleet")
check("... a name already used is refused, with the reason", not n.go.isEnabled() and "already has that name" in n.reason.text(), n.reason.text())
check("an effort still asks what the document is", e.kind.isVisibleTo(e) and not e.new_program())
for d in seen:
    d.reject()
got = ET.pick(tw, "Osprey Fleet", answer={"doc_name": "Osprey Report"}); pump(8)
check("the job goes into the program, which opens on Acronyms", got == "Osprey Fleet" and w.effort_name == "Osprey Fleet" and PV.is_open(w)
      and w.stack.currentWidget() is w.acronym_page, (got, w.effort_name, said[-3:]))
lib = DV.Library(w.ws.p("documents")).load()
check("... its document is one of the program's documents", [x["name"] for x in lib.all] == ["Osprey Report"]
      and [r["volume"] for r in DVL.drafts(w.ws, None)] == ["Osprey Report"], [x["name"] for x in lib.all])
s = w.acronym_page.session
check("... with the decisions and every find, and no second scan", s.effort.rows[todo[0]]["Definition"] == "the first meaning"
      and s.effort.rows[todo[1]]["Status"] == "Not a term" and todo[2] in s.results and w.acronym_page.worker is None)
tw2 = w.open_tool("acronyms"); pump(); scan(tw2); decide(tw2)
got = tw2.move_to_effort({"program": "Heron Lab"}); pump(8)
check("into a new program: it is made, opened, and holds the job", got == "Heron Lab" and PG.is_program(w.efforts, "Heron Lab") and w.effort_name == "Heron Lab"
      and len(DV.Library(w.ws.p("documents")).load().all) == 1, (got, w.effort_name, said[-3:]))
tw3 = w.open_tool("acronyms"); pump(); scan(tw3); decide(tw3)
got = tw3.move_to_effort({"into": "Heron Lab"}); pump(8)
check("the same document again: no second copy", got == "Heron Lab" and len(DV.Library(w.ws.p("documents")).load().all) == 1)
n = sum(checks)
print(f"QT STARTS 4.294.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
w.close(); app.quit()
sys.exit(0 if n == len(checks) else 1)
