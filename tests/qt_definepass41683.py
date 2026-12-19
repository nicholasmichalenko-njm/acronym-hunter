"""4.168.3 offscreen (DF1; Nicholas 2026-12-09 10:30 MT: "I need to be able to go through them quickly and select and
have them auto proceed to define ... the process of choosing definitions needs to be way faster"; cards T13 "A define
pass on The list" and T14 "Fill them all with one button"). On the list, Show: No definition yet is the define pass:
the term's known meanings above the preview, a click or 1 to 5 writes the definition and moves to the next term with
none; No meaning yet (0) moves on without writing (NM1); one line says how many have no definition and how many have
one known meaning, with Fill the ones with one meaning and Undo. A term with two or more known meanings is never
filled; the customer's list wins over the database. Fictional content (the Kestrel program)."""
import csv, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from docx import Document
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrdefineui as DU, effortlistpage as ELP
import acrdefine as DF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    for t, dn in (("KGS", "Kestrel Ground Station"), ("KTV", "Kestrel Test Vehicle"), ("KTV", "Kestrel Television"),
                  ("KSE", "Kestrel Support Equipment"), ("KOC", "Kestrel Operations Center"), ("KDR", "Kestrel Data Relay")):
        wr.writerow([t, dn, "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_define.docx")
d = Document()
for ln in ("The KGS team, the KTV crew and the KSE store meet at the KOC each week.",
           "The KDR link and the KQZ panel are tested by the KGS team with the KTV crew."):
    d.add_paragraph(ln)
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.client_lists(paste=("RFP acronym list", "KSE - Kestrel Space Element"))
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
ALL = ["KDR", "KGS", "KOC", "KQZ", "KSE", "KTV"]
check("the scan found the terms", set(ALL) <= set(s.results), sorted(s.results))
s.add(ALL)
for t in ALL:                                   # in the list, each with no definition: where his database load left him
    s.effort.add_or_update(t, change_note="test", Definition="")
s._save_effort_list(); s.apply_effort()
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
rows = lambda: E.EffortList(LIST).load().rows
check("six terms in the list with no definition", all(not (rows()[t].get("Definition") or "").strip() for t in ALL), rows())

check("the terms the pass walks, in the list's order", DF.todo(s) == ALL, DF.todo(s))
one = DF.single(s)
check("one known meaning: KGS, KOC, KDR from the database, KSE from the customer's list (it wins over the database)",
      one == {"KGS": "Kestrel Ground Station", "KOC": "Kestrel Operations Center", "KDR": "Kestrel Data Relay", "KSE": "Kestrel Space Element"}, one)
check("... two known meanings (KTV) and none (KQZ) are not among them", "KTV" not in one and "KQZ" not in one)
check("the line says both counts", DF.line(s) == "6 have no definition. 4 have one known meaning.", DF.line(s))

check("the line and its button are hidden until Show is No definition yet", lp.define_line.isHidden())
lp.f_status.setCurrentText("No definition yet"); app.processEvents()
check("Show: No definition yet starts the pass: the line shows, with Fill the ones with one meaning", not lp.define_line.isHidden()
      and lp.define_text.text() == "6 have no definition. 4 have one known meaning." and lp.b_fill.text() == "Fill the ones with one meaning"
      and lp.b_fill.isEnabled() and lp.b_fill_undo.isHidden(), lp.define_text.text())
check("... the button is on the line, not on the bar (the bar stays at five)", lp.b_fill.parent() is lp.define_line)
check("... the first term with none is selected", lp.selected() == ["KDR"], lp.selected())
lp.select(["KTV"]); app.processEvents()
pan = lp.others_view
picks = lambda v: [b for b in v.findChildren(QPushButton) if b.text() != "Edit"]      # ME1: Edit stands beside a database meaning
labs = [b.text() for b in picks(pan)]
check("KTV's meanings are above the preview, numbered, then Type a new meaning and No meaning yet (0)",
      labs[:2] == ["1  Kestrel Test Vehicle", "2  Kestrel Television"] and labs[-2:] == ["Type a new meaning...", "0  No meaning yet"], labs)
check("... each says where it comes from", all("database" in x.toolTip() for x in picks(pan)[:2]))
DU.take(lp, 2); app.processEvents()
check("2 writes the second meaning", rows()["KTV"]["Definition"] == "Kestrel Television", rows()["KTV"])
check("... KTV leaves the pass and the next term with none is selected", "KTV" not in lp.terms and len(lp.selected()) == 1, (lp.terms, lp.selected()))
lp.select(["KSE"]); app.processEvents()
labs = [b.text() for b in picks(lp.others_view)]
check("the customer's list comes first, by name", labs[0] == "1  Kestrel Space Element" and "RFP acronym list" in picks(lp.others_view)[0].toolTip(), labs)
lp.select(["KQZ"]); app.processEvents()
labs = [b.text() for b in lp.others_view.findChildren(QPushButton)]
check("a term with no known meaning still has Type a new meaning and No meaning yet", labs == ["Type a new meaning...", "0  No meaning yet"], labs)
DU.take(lp, 0); app.processEvents()
check("0, No meaning yet, writes nothing and moves on", not rows()["KQZ"].get("Definition") and lp.selected() and lp.selected() != ["KQZ"], lp.selected())
check("a number past the meanings does nothing", DU.take(lp, 5) is False)
from PySide6.QtGui import QShortcut
keys = sorted(sc.key().toString() for sc in lp.table.findChildren(QShortcut))
check("the keys 0 to 5 work while the list has the focus (and Enter, 4.229.0: Add to the list on a green row)",
      keys == ["0", "1", "2", "3", "4", "5", "Return"], keys)

n = DU.fill_all(lp); app.processEvents()
r = rows()
check("Fill the ones with one meaning writes the four, and only them", n == 4 and r["KGS"]["Definition"] == "Kestrel Ground Station"
      and r["KSE"]["Definition"] == "Kestrel Space Element" and r["KOC"]["Definition"] and r["KDR"]["Definition"] and not r["KQZ"].get("Definition"), r)
check("... it says how many were written and offers Undo", lp.define_text.text().startswith("4 definitions written.") and not lp.b_fill_undo.isHidden()
      and lp.b_fill_undo.text() == "Undo", lp.define_text.text())
check("... what is left: KQZ", lp.terms == ["KQZ"], lp.terms)
lp.edit_definition(text="Kestrel Ops Centre", term="KOC")
u = DU.fill_undo(lp); app.processEvents()
r = rows()
check("Undo takes back what Fill wrote", u == 3 and not r["KGS"].get("Definition") and not r["KSE"].get("Definition") and not r["KDR"].get("Definition"), r)
check("... but not a definition changed since, nor one picked by hand", r["KOC"]["Definition"] == "Kestrel Ops Centre" and r["KTV"]["Definition"] == "Kestrel Television", r)
check("... and the line counts again", lp.define_text.text() == "4 have no definition. 3 have one known meaning." and lp.b_fill_undo.isHidden(), lp.define_text.text())
lp.f_status.setCurrentText("All statuses"); app.processEvents()
check("leaving No definition yet ends the pass", lp.define_line.isHidden())
lp.select(["KGS"]); app.processEvents()
check("... and the side shows the suggestions as before", lp.others_view is None or not lp.others_view.findChildren(QPushButton))
n = sum(checks)
print(f"QT DEFINEPASS 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
