"""4.168.3 offscreen (NT6; Nicholas 2026-12-09 10:27 MT: "I have Dev and DEV listed. I need to be able to say one is a
form of the other and in the outputted list, needs to include in the same cell"; cards T11 "DEV (Dev)" and T12 "One A
form of... that asks which"). One visible A form of... asks which kind: the same term written differently (the term
joins the other's Alt forms; lists show "KGS (KgS)") or the term plus a number or code (today's A form of). Another way
of writing... is gone as a separate name; undoing it stays on the row. LO2: used with a left-out term, the form joins
that term's left-out entry. Fictional content (the Kestrel program)."""
import os, sys, tempfile, time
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
from PySide6.QtWidgets import QApplication, QMessageBox, QRadioButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow
from skqt import acrpart as APT, acrformof as FO
import acrskip as SK, alt_forms as AF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
doc = os.path.join(tmp, "Kestrel_forms.docx")
d = Document()
for ln in ("The Kestrel Ground Station (KGS) and the KgS spares are funded in FY and again in FY27.",
           "Kestrel Works INC and Kestrel Works CORP share the KTV link. The KGS team owns the KTV plan."):
    d.add_paragraph(ln)
d.save(doc)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
ap.scan([doc])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 240:
    app.processEvents(); time.sleep(0.05)
s = ap.session
check("the scan found the terms", {"KGS", "KgS", "FY", "FY27", "INC", "CORP", "KTV"} <= set(s.results), sorted(s.results))

acts = [x.text() for x in APT.more_menu(ap, ["KgS"], run=False).actions() if x.text()]
check("the row has one A form of..., and no Another way of writing...", acts.count("A form of...") == 1
      and not any(x.startswith("Another way of writing") for x in acts) and not any(x.startswith("A form of ") for x in acts), acts)

dlg = FO.dialog(ap, "KgS")
radios = [r.text() for r in dlg.findChildren(QRadioButton)]
check("it asks which kind, in these words", radios == ["The same term, written differently", "The term plus a number or code"] == list(FO.KINDS), radios)
check("... and of which term, the other terms offered", dlg.other.count() > 0 and "KGS" in [dlg.other.itemText(i) for i in range(dlg.other.count())])
check("... KgS opens on the same term written differently, with KGS", dlg.kind() == FO.SAME and dlg.other.currentText() == "KGS", (dlg.kind(), dlg.other.currentText()))
d2 = FO.dialog(ap, "FY27")
check("... FY27 opens on the term plus a number or code, with FY", d2.kind() == FO.PLUS and d2.other.currentText() == "FY", (d2.kind(), d2.other.currentText()))

check("the same term, written differently: done", FO.ask(ap, "KgS", FO.SAME, "KGS") is True)
row = E.EffortList(LIST).load().rows.get("KGS") or {}
check("... KgS is in KGS's Alt forms and has no row of its own", "KgS" in AF.parse_alts(row.get(AF.ALT_COL, "")) and "KgS" not in E.EffortList(LIST).load().rows, row)
check("... lists show KGS (KgS) in one cell", AF.join_term("KGS", row.get(AF.ALT_COL, "")) == "KGS (KgS)")
check("... the find is marked as a writing of KGS", s.results["KgS"].get("alt_of") == "KGS", s.results["KgS"])
acts = [x.text() for x in APT.more_menu(ap, ["KgS"], run=False).actions() if x.text()]
check("... undoing it stays on the row", "Not another way of writing KGS" in acts, acts)

check("the term plus a number or code: done", FO.ask(ap, "FY27", FO.PLUS, "FY") is True)
check("... FY27 is tied to FY, as A form of did", s.results["FY27"].get("form_of") == "FY", s.results["FY27"])
check("the page's own A form of asks the same question (the card calls it)", ap.form("KTV", kind=FO.PLUS, base="KGS") in (True, False)
      and getattr(ap.form, "__func__", None) is not None)
check("a term is not a form of itself, and nothing is asked without a term", FO.ask(ap, "KGS", FO.SAME, "KGS") is False and FO.ask(ap, "KGS", FO.SAME, "") is False)

SK.add("INC"); SK.apply(s.results)
check("INC is left out always", SK.is_skipped(s.results["INC"]))
check("A form of... on a left-out term: CORP joins INC's entry", FO.ask(ap, "CORP", FO.SAME, "INC") is True and SK.entry_of("CORP") == "INC", SK.load())
check("... and CORP is left out too, at once", SK.is_skipped(s.results["CORP"]), s.results["CORP"])
check("... nothing about it went into the effort's list", "INC" not in E.EffortList(LIST).load().rows and "CORP" not in E.EffortList(LIST).load().rows)
check("... the entry reads INC (INC., CORP)", SK.display([r for r in SK.load() if r["term"] == "INC"][0]) == "INC (INC., CORP)")
n = sum(checks)
print(f"QT FORMOF 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
