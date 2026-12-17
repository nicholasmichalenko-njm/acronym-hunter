"""4.216.0 (fix): Select a file on Acronyms lists every document in the effort's Documents. Nicholas, 2026-12-17 14:49 MT
(4.207.0): "when I try to select a file in acronyms, it claims there are no files in the effort. Adding a file works but
I already added them to the documents tab for the effort". The cause: Select a file (4.187.7) listed only the
customer's documents and the files typed Draft; a document typed Reference, Outline or nothing, or one of ours kept
for reference, was left out, so an effort holding only those said "No documents in this effort yet". Every readable
document there is now listed: the customer's, our drafts, then the effort's other documents, and an other document
ticked is read with the files read before. Offscreen, on the fictional Kestrel effort. Fictional content only."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import draftvols as DV, effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

hangguard.arm("QT SELECT ALL 42160", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
d = os.path.join(tmp, "Kestrel"); os.makedirs(d)
L = E.EffortList(os.path.join(d, "Kestrel_Effort_List.xlsx"), "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=L.path)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


def put(name, sample, category, draft=False):
    src = os.path.join(A.BASE_DIR, "test_samples", sample)
    p = os.path.join(tmp, "files", name + os.path.splitext(sample)[1]); os.makedirs(os.path.dirname(p), exist_ok=True)
    shutil.copy(src, p)
    doc, _v = lib.add(p, [{"x": "1"}], doc_name=name, who="test", category=category, when="2026-12-17T09:00", save=False)
    doc["draft"] = draft
    return p


w.open_effort("Kestrel"); pump()
lib = DV._library(w.ws)
NOTE = put("Kestrel Design Note", "Kestrel_Design_Note.docx", "ours")              # one of ours, no type
MANUAL = put("Kestrel Program Manual", "Kestrel_Program_Manual.pdf", "bidders")     # in the customer's folder, for reference
lib.save()
w.go("acronyms"); pump()
ap = w.acronym_page
from skqt import acrselect as SL

# ---- his case: Documents holds files, none of them the customer's or a draft
got = SL.files(ap)
check("Select a file lists the effort's other documents", sorted(n for _k, n, _p in got) == sorted([os.path.basename(NOTE), os.path.basename(MANUAL)]), got)
check("... as other documents", {k for k, _n, _p in got} == {SL.OTHER}, got)
said = []
real = ap.host.status
ap.host.status = lambda *a, **k: said.append(a[0] if a else "")
SL.choose(ap, run=False)
ap.host.status = real
check("it does not say the effort has no documents", not any("No documents" in s for s in said), said)
check("... and opens the window with a box for each", len(getattr(ap, "_select_boxes", []) or []) == 2,
      [cb.text() for cb, _g in getattr(ap, "_select_boxes", []) or []])
from PySide6.QtWidgets import QLabel
heads = [x.text() for x in ap._select_dialog.findChildren(QLabel)]
check("... under the heading Other documents in this effort", SL.OTHER_HEAD in heads, heads)
ap._select_dialog.close()

# ---- the customer's and a draft still come first, in their own groups
CUST = put("Kestrel PDR Briefing", "Kestrel_PDR_Briefing.pptx", "customer")
DRAFT = put("Kestrel Technical Volume", "Kestrel_Technical_Volume.docx", "ours", draft=True)
lib.save()
got = SL.files(ap)
kinds = [k for k, _n, _p in got]
check("the customer's first, then our drafts, then the others", kinds == [SL.CUSTOMER, SL.DRAFT, SL.OTHER, SL.OTHER], got)
check("a draft is not listed again as another document", sum(1 for _k, _n, p in got if os.path.normcase(p) == os.path.normcase(DRAFT)) == 1, got)

# ---- an other document ticked is read with the files read before
w0 = SL.read(ap, [g for g in got if g[0] == SL.OTHER and g[2] == NOTE])
check("reading another document starts a read", w0 is not None)
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    pump()
pump(20)
paths = [os.path.normcase(p) for p in ((ap.session.last_scan or {}).get("paths") or [])]
check("... and the file is among the files read", os.path.normcase(NOTE) in paths, paths)

# ---- an effort with nothing in Documents still says so
lib.all = []; lib.save()
said = []
ap.host.status = lambda *a, **k: said.append(a[0] if a else "")
SL.choose(ap, run=False)
ap.host.status = real
check("an empty Documents still says there is nothing to select", any("No documents" in s for s in said), said)

print(f"\n{sum(checks)}/{len(checks)} passed", flush=True)
hangguard.end(0 if all(checks) else 1)
