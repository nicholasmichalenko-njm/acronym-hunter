"""4.168.2 and 4.168.3 offscreen: today's steps on the card for a find to decide (claude/stationkeeper-acronyms-direction.md,
"The Acronyms tabs, rethought by the steps of the job", his answers of 2026-12-09). LO1: Skip always reads Leave out
always. NM1: a No meaning yet row, key 0, and Add says it adds with no meaning yet. TX1: a meaning the text spells out is
on the card with its place. AR1: Author review (R) with a meaning picked adds the term with it and marks it for its
author; with none it marks the find as 4.168.1 did. EM1 and ME1: Edit beside a meaning in the list or in the Acronym Database.
Invented terms, fictional file."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrkeepbar as KB, acrmove as MV
import acrkeep as KP
import acrpages as AG
import acrfix as F
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


SOW = make("Kestrel_Card_SOW.docx", [
    ("1. SCOPE", "The contractor shall install the ZQPM unit beside the rack and test the Kestrel Wide Band Relay (KWBR) under the HZ27 plan. The KDRL is new."),
    ("2. DELIVERY", "The ZQPM unit ships with one KTVX-8 cable.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
__import__("listcard").as_finder_list(ap)   # 4.212.0 (AM3): the list card as the Acronym Finder shows it
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW])
from skqt import decidecard as DD, acrmargin as MG
from skqt import acrdecide


def labels(bar):
    return [b.text() for b in bar.findChildren(QPushButton) if b.isVisibleTo(bar) and b.text() != "Pin to the right"] if bar is not None else []


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()
    return key


def pick(term, n=0):
    idx = [i for i, x in enumerate(op.items) if x.get("term") == term and op.visible(i) and not x.get("behind")]
    op.select(idx[n:n + 1]); app.processEvents()
    return op.bar


import acrreview as AR
import acrlater as LT

rows = lambda: s.effort.rows
os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
s.results["ZQPM"].update(in_db=True, definitions=["Kestrel Quick Power Module", "Kestrel Quality Process Manual"])
show("SCOPE")
b = pick("ZQPM")
check("LO1 (4.189.0, EL2; 4.233.0 NC1): leaving a word out is Exclusion list: every effort, on the card",
      b.excl["every"].text() == "Exclusion list: every effort" and "Skip always" not in labels(b), labels(b))
check("NM1: a No meaning yet row closes the meanings (4.187.11: no key shown)", b.none_row.text.text() == "No meaning yet" and not hasattr(b.none_row, "key")
      and b.none_row.isVisibleTo(b), labels(b))
check("... the first meaning is still picked as the card opens, so the row is not marked", b.picked == ["Kestrel Quick Power Module"] and not b.none_row.mark.isChecked())
b.keys["0"](); app.processEvents()
check("0 unpicks every meaning and marks the row", b.picked == [] and b.none_row.mark.isChecked() and DD.picked_text(b) == "")
check("... and Add says what it will do", b.main.text() == "Add with no meaning yet", b.main.text())
b.keys["1"](); app.processEvents()
check("a meaning picked again takes the mark off the row and Add reads as before", not b.none_row.mark.isChecked() and b.main.text() == "Add to effort list", b.main.text())
b.none_row.mousePressEvent(None); app.processEvents()
check("a click on the row is the same as 0", b.picked == [] and b.none_row.mark.isChecked())
b.keys["enter"](); app.processEvents()
check("Add with no meaning yet: ZQPM is in the list with no definition", rows().get("ZQPM", {}).get("Status") == E.IN and not rows()["ZQPM"].get("Definition"), rows().get("ZQPM"))

b = pick("KWBR")
check("TX1: the meaning the text spells out is on the card, with its place", b.all_means and b.all_means[0]["definition"] == "Kestrel Wide Band Relay"
      and b.all_means[0]["src"] == "From the text, under 1. SCOPE", b.all_means[:1])
check("... and it is the one picked as the card opens", b.picked == ["Kestrel Wide Band Relay"])
check("AR1: the card still has one Author review button, key R (no second control; 4.212.0: Tag: Author Review)", [x for x in labels(b) if "Author Review" in x] == ["Tag: Author Review"], labels(b))
check("... its hover says what a press does with a meaning picked", "adds it with the meaning picked" in b.b_later.toolTip(), b.b_later.toolTip())
b.keys["R"](); app.processEvents()
ws = w.ws
check("R with a meaning picked: KWBR is in the list with that meaning", rows().get("KWBR", {}).get("Definition") == "Kestrel Wide Band Relay", rows().get("KWBR"))
check("... and marked Author review, with the definition to confirm", AR.is_marked(ws, "KWBR") and AR.marked(ws)["KWBR"].get("note") == "Kestrel Wide Band Relay", AR.marked(ws).get("KWBR"))
check("... the line says both", "added to the effort list" in op.undo_lab.text() and "Author review" in op.undo_lab.text(), op.undo_lab.text())
op.undo_last(); app.processEvents()
check("Undo takes both back", "KWBR" not in rows() and not AR.is_marked(ws, "KWBR"), (rows().get("KWBR"), AR.marked(ws)))
b = pick("KDRL")
check("a find with no meaning known: the No meaning yet row is marked as the card opens", b.picked == [] and b.none_row.mark.isChecked())
b.keys["R"](); app.processEvents()
check("R with no meaning: the find is marked for author review and stays to decide, as in 4.168.1",
      "KDRL" not in rows() and LT.marks(s).get("KDRL", {}).get("reason") == "author" and not AR.is_marked(ws, "KDRL"), (rows().get("KDRL"), LT.marks(s).get("KDRL")))

# EM1 and ME1: Edit beside a meaning
s.add(["HZ27"], "Kestrel Hazard Zoen 27")
s.results["HZ27"].update(in_db=True, definitions=["kestrel hazard plan"])
import csv
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as fh:
    wr = csv.writer(fh); wr.writerow(["Term", "Definition", "Category", "Action"]); wr.writerow(["HZ27", "kestrel hazard plan", "Acronym", "Include"])
show("SCOPE")
b = pick("HZ27")
ed = {r.meaning: r for r in b.mean_rows}
check("EM1: a meaning in the list has Edit beside it", ed["Kestrel Hazard Zoen 27"].edit is not None and ed["Kestrel Hazard Zoen 27"].edit.text() == "Edit")
check("ME1: so has a meaning from the Acronym Database", ed["kestrel hazard plan"].edit is not None)
DD.edit(op, b, ed["Kestrel Hazard Zoen 27"], new="Kestrel Hazard Zone 27"); app.processEvents()
check("the misspelling is corrected in the effort's list", rows()["HZ27"]["Definition"] == "Kestrel Hazard Zone 27", rows()["HZ27"])
b = op.bar
check("... and the card shows the corrected meaning", "Kestrel Hazard Zone 27" in [r.meaning for r in b.mean_rows], [r.meaning for r in b.mean_rows])
DD.edit(op, b, next(r for r in b.mean_rows if r.meaning == "kestrel hazard plan"), new="Kestrel Hazard Plan"); app.processEvents()
check("a database meaning is corrected in the Acronym Database", [r[2] for r in A.read_db_rows() if r[0] == "HZ27"] == ["Kestrel Hazard Plan"], A.read_db_rows())
check("... and on the card", "Kestrel Hazard Plan" in [r.meaning for r in op.bar.mean_rows], [r.meaning for r in op.bar.mean_rows])
s.results["HZ27"].update(client_definitions=["Kestrel Hazard Zone"], client_sources=["Kestrel Acronym List.xlsx"])
show("SCOPE"); b = pick("HZ27")
check("the customer's meaning has no Edit: it is the customer's", next(r for r in b.mean_rows if r.meaning == "Kestrel Hazard Zone").edit is None)

# 4.219.0: Edit pressed on the card itself (the box asks for the wording). In 4.207.0 the box for a meaning from my
# database was given the card's helper in place of a window and Qt refused it: the error asking to continue or restart.
from PySide6.QtWidgets import QDialog, QLineEdit
_exec = QDialog.exec
asked = []


def answer(d, words):
    asked.append(d.parent()); d.findChild(QLineEdit).setText(words)
    return QDialog.Accepted


s.results["HZ27"].update(client_definitions=[], client_sources=[])
show("SCOPE"); b = pick("HZ27")
QDialog.exec = lambda d: answer(d, "Kestrel Hazard Planning")
fails = []
_hook, sys.excepthook = sys.excepthook, lambda *a: fails.append(a[1])     # what the app shows as the error
next(r for r in b.mean_rows if r.meaning == "Kestrel Hazard Plan").edit.click(); app.processEvents()
crash = fails[0] if fails else None
check("Edit on a meaning from the Acronym Database opens the box and does not fail", crash is None and len(asked) == 1, crash)
check("... the box belongs to the Acronyms page", bool(asked) and asked[-1] is not None, asked)
check("... and the database takes the wording typed", "Kestrel Hazard Planning" in [r[2] for r in A.read_db_rows() if r[0] == "HZ27"], A.read_db_rows())
b = op.bar
next(r for r in b.mean_rows if r.meaning == "Kestrel Hazard Zone 27").edit.click(); app.processEvents()
crash = fails[0] if fails else None
check("Edit on a meaning in the effort's list opens the box too", crash is None and len(asked) == 2, crash)
check("... and the list takes the wording typed", rows()["HZ27"]["Definition"].startswith("Kestrel Hazard Planning"), rows()["HZ27"])
QDialog.exec = lambda d: QDialog.Rejected
check("Cancel changes nothing", DD.edit(op, op.bar, op.bar.mean_rows[0]) is False)
QDialog.exec = _exec; sys.excepthook = _hook
n = sum(checks)
print(f"QT CARDSTEPS 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
