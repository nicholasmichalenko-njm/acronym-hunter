"""SF3 (4.167.4; his hands-on sign-off of acronyms, 2026-12-08): "What if I begin the acronym process but forget to add
the acronym database or the customer acronym database? I need to be able to add it before mid or after the acronym
process and have a way to decide what meanings they carry." A customer's list or a database added after terms were
decided applies at once (the effort's files are read again, no Scan again to remember); the toast says how many decided
terms now differ; The list's Show has Meanings that differ from the customer's list, and Use this beside the row picks
the customer's meaning. Offscreen; invented terms in a fictional document."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP, docxw
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import effortlistpage as LP
import acrcustlist as CL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
DOC = os.path.join(tmp, "Kestrel Ops Plan.docx")
d = docxw.Doc(); d.heading("Operations", 1)
d.rich([("The KMOC runs the KLEOP. The KMOC staff join each KLEOP rehearsal. The KQVX log closes each pass.", None)])
d.save(DOC)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
said = []
w.toast = lambda text: said.append(text)
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page


def settle():
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    app.processEvents()


ap.scan([DOC]); settle()
s = ap.session
check("the terms are found", all(t in s.results for t in ("KMOC", "KLEOP")), sorted(s.results))
s.add(["KMOC"], "Kestrel Mission Ops Cell")          # decided before the customer's list was added
check("decided with our own meaning", (s.effort.rows.get("KMOC") or {}).get("Definition") == "Kestrel Mission Ops Cell")

# the customer's list, added part way through
CSV = os.path.join(tmp, "Section L acronyms.csv")
open(CSV, "w", encoding="utf-8").write("Acronym,Definition\nKMOC,Kestrel Mission Operations Center\n"
                                       "KLEOP,Kestrel Launch and Early Orbit Phase\n")
del said[:]
ap.client_lists(add_paths=[CSV], run=False)
check("SF3: adding a list after a scan reads the files again at once", ap.worker is not None)
check("SF3: the toast says it is applied, not to scan again", said and "Scan again" not in said[0] and "again" in said[0], said)
settle()
check("SF3: the list's meaning is on the term still to decide", s.results["KLEOP"].get("client_definitions") == ["Kestrel Launch and Early Orbit Phase"],
      s.results["KLEOP"].get("client_definitions"))
check("SF3: a decided term keeps our meaning (nothing is changed on its own)",
      (s.effort.rows.get("KMOC") or {}).get("Definition") == "Kestrel Mission Ops Cell")
check("SF3: the decided term that differs is named", CL.differs(s.results, s.effort.rows) == ["KMOC"], CL.differs(s.results, s.effort.rows))
check("SF3: the scan's toast counts it and says where to decide", any("1 decided term differs from the customer's list" in x
                                                                       and LP.CUSTDIFF in x for x in said), said)

# SF17 (4.167.5): which meaning wins, term by term, opens by itself after the late list
from skqt import meanwins as MW
for _ in range(5):
    app.processEvents()
mw = getattr(ap, "meanwins", None)
check("SF17: Which meaning wins opens by itself, with KMOC: yours and the customer's", mw is not None and mw.isVisible()
      and [r["term"] for r in mw.items] == ["KMOC"] and mw.items[0]["mine"] == "Kestrel Mission Ops Cell"
      and mw.items[0]["theirs"][0]["definition"] == "Kestrel Mission Operations Center", getattr(mw, "items", None))
check("SF17: ... and the toast says so", any("Which meaning wins is open" in x for x in said), said)
check("SF17: Keep mine is the choice on every row until changed", mw.choices() == {"KMOC": None})
mw.apply(); app.processEvents()
check("SF17: Keep mine keeps your meaning and is not asked again", (s.effort.rows.get("KMOC") or {}).get("Definition")
      == "Kestrel Mission Ops Cell" and MW.rows(s) == [], MW.rows(s))
s.add(["KLEOP"], "Kestrel Launch Ops")
w2 = MW.open_window(ap, run=False)
check("SF17: a new difference is asked (KLEOP)", w2 is not None and [r["term"] for r in w2.items] == ["KLEOP"])
w2.all(1)
check("SF17: Use all theirs picks theirs on every row", w2.choices() == {"KLEOP": "Kestrel Launch and Early Orbit Phase"})
w2.apply(); app.processEvents()
check("SF17: Use theirs puts their meaning in your list", (s.effort.rows.get("KLEOP") or {}).get("Definition")
      == "Kestrel Launch and Early Orbit Phase")
check("SF17: nothing left to choose", MW.open_window(ap, run=False) is None)
# Keep both (his words 2026-12-08: "Efforts will sometimes have multiple definitions for the same acronym")
s.add(["KLEOP"], "Kestrel Launch Ops")
w3 = MW.open_window(ap, run=False)
w3.groups["KLEOP"].button(2).setChecked(True)
check("SF17: Keep both is on the row", w3.choices() == {"KLEOP": ("both", "Kestrel Launch and Early Orbit Phase")}, w3.choices())
w3.apply(); app.processEvents()
check("SF17: Keep both puts both meanings on the row", (s.effort.rows.get("KLEOP") or {}).get("Definition")
      == "Kestrel Launch Ops; Kestrel Launch and Early Orbit Phase", (s.effort.rows.get("KLEOP") or {}).get("Definition"))
check("SF17: ... and it no longer differs, nor is asked again", "KLEOP" not in CL.differs(s.results, s.effort.rows) and MW.rows(s) == [])
from skqt import acrothers as AO
check("SF17: on The list, Keep both beside a meaning adds it to the row's", AO.pick("Program Manager", [{"definition": "Project Management"}], "both0")
      == "Program Manager; Project Management" and AO.pick("x", [{"definition": "Project Management"}], "0") == "Project Management")
import acrfix as FX
rx = FX._spelled_rx("KLEOP", "Kestrel Launch Ops; Kestrel Launch and Early Orbit Phase")
check("SF17: Check the drafts takes either meaning as the spelled-out first use",
      rx.search("the Kestrel Launch Ops (KLEOP) team") and rx.search("Kestrel Launch and Early Orbit Phase (KLEOP)")
      and FX.meanings("Kestrel Launch Ops; Kestrel Launch and Early Orbit Phase")[0] == "Kestrel Launch Ops")

# The list: Show the ones that differ, then Use this beside the row
w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
lp.refresh()
i = lp.f_status.findText(LP.CUSTDIFF)
check("SF3: The list's Show has Meanings that differ from the customer's list", i >= 0)
lp.f_status.setCurrentIndex(i); app.processEvents()
check("SF3: only KMOC shows", lp.terms == ["KMOC"], lp.terms)
lp.select(["KMOC"]); app.processEvents()
ov = lp.others_view
cust = [x for x in (getattr(ov, "meanings", None) or []) if x.get("customer")]
check("SF3: beside the row, the customer's meaning with Use this", cust and cust[0]["definition"] == "Kestrel Mission Operations Center",
      getattr(ov, "meanings", None))
ov.linkActivated.emit(str(ov.meanings.index(cust[0]))); app.processEvents()
check("SF3: Use this makes the customer's meaning the list's", (s.effort.rows.get("KMOC") or {}).get("Definition")
      == "Kestrel Mission Operations Center")
check("SF3: then nothing differs", CL.differs(s.results, s.effort.rows) == [])

# a database loaded part way through applies at once too
w.go("acronyms"); app.processEvents()
DB = os.path.join(tmp, "Our database.csv")
open(DB, "w", encoding="utf-8").write("Term,Definition\nKQVX,Kestrel Quality Verification Exchange\n")
del said[:]
w.settings_page.load_master(DB)
check("SF3: loading a database with an effort open reads its files again at once", ap.worker is not None)
check("SF3: its toast does not ask for a scan", said and "Scan again to use it" not in said[0], said)
settle()
check("SF3: the database's meaning is on the term", "Kestrel Quality Verification Exchange" in str(s.results["KQVX"].get("definitions")),
      s.results["KQVX"].get("definitions"))

# SF11 (4.167.4): "fix the acronym in the list by double click to fix the read and therefore the acronym in the list"
w.go("acrlist"); app.processEvents()
lp.f_status.setCurrentIndex(1); app.processEvents()               # All statuses
from skqt import acrlistbar as LB
check("SF11: Fix the term is on the row", "Fix the term (read wrong)..." in [x for x, _f in LB.row_actions(lp)])
lp.fix_term(right="KMOCC", term="KMOC"); app.processEvents()
rows = s.effort.rows
check("SF11: the fixed term takes the row, with its meaning", (rows.get("KMOCC") or {}).get("Definition") == "Kestrel Mission Operations Center",
      rows.get("KMOCC"))
check("SF11: what was read is no longer in the list as a term", str((rows.get("KMOC") or {}).get("Status", "Not a term")) == "Not a term"
      or s.results.get("KMOC", {}).get("part_of") == "KMOCC", (rows.get("KMOC"), s.results.get("KMOC", {}).get("part_of")))

w.close()
print(f"\n{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
