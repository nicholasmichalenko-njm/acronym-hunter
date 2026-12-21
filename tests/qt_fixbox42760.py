"""4.276.0 (combined): a find fixed on its card and added to the effort list keeps a box on the page (his words
2026-12-21 16:29 MT: "And sometimes fixing and adding to the effort list the word no longer has a box around it for me to
select."). A misread fixed (TWAS read, TWAs written; C0NOPS read, CONOPS written) is not in the page's reading, so no
reading boxed it; a find edited to a longer term the reading split (18 / SDS) neither. The fixed term now keeps the find's
box on that page; a click on it opens its card again. Fictional (the Kestrel set); the picture reader is a stand-in."""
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
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
import pictures as PIC
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrdecide as DC, decidecard as DD
import acrpages as AG
import acrmore as AM
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
LINES = [((40, 40, 300, 80), "TWAS PLAN", 0.95), ((40, 140, 420, 180), "C0NOPS REVIEW", 0.95),
         ((40, 240, 90, 280), "18", 0.95), ((100, 240, 200, 280), "SDS RACK", 0.95),
         ((40, 340, 420, 380), "QZT BAY", 0.95), ((40, 440, 420, 480), "HDQ-7 LINK", 0.95)]
A.scan_readings = lambda b: [(bx, t, c, "read") for bx, t, c in LINES]
PIC.read_region_lines = lambda crop: [((0, 0, crop.width, crop.height), "QZT", 0.93)]
import picreadings as PR
PR.get = lambda key: None; PR.put = lambda *a, **k: None; PR.flush = lambda *a, **k: None
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
d = docx.Document()
d.add_heading("1. SCOPE", 1)
d.add_paragraph("The pump bay holds the QVRP binder beside the HZQT plan.")
DOC = os.path.join(tmp, "Kestrel_Fixbox_SOW.docx"); d.save(DOC)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
PNG = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_System_Diagram.png")
ap.scan([DOC, PNG])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
s = ap.session
PKEY = "Kestrel_System_Diagram.png (Image)"
for t in ("TWAS", "C0NOPS", "SDS", "QZT", "HDQ"):                 # the picture's finds (the scan here reads no pictures)
    if t not in s.results:
        AM.add_manual(s, t, "Acronym", "", document=PKEY, to=("results",))
ap.fill(); app.processEvents()
from skqt import acrpageview as APV
APV._PICS.pop(PKEY, None)
op.fill(); op.go(PKEY); op.wait(); app.processEvents()
check("the picture shows with its finds", op.state == "picture" and {"TWAS", "C0NOPS", "SDS"} <= {x["term"] for x in op.items},
      [x["term"] for x in op.items])


def edit_add(term, right):
    i = next(i for i, x in enumerate(op.items) if x["term"] == term and op.visible(i))
    box = op.items[i]["box"]
    op.select([i]); app.processEvents()
    f = op.bar
    DD.open_fix(op, f); f.cand.setText(right); app.processEvents()
    f.fix_add.click(); app.processEvents()
    op.select([]); app.processEvents()
    return box


def boxed(term, near):
    cx, cy = (near[0] + near[2]) / 2, (near[1] + near[3]) / 2
    return [i for i, x in enumerate(op.items) if x["term"] == term and op.visible(i) and not x.get("behind")
            and x["box"][0] - 6 <= cx <= x["box"][2] + 6 and x["box"][1] - 6 <= cy <= x["box"][3] + 6]


# ---- a misread that differs only in capitals (TWAS read, TWAs written)
b1 = edit_add("TWAS", "TWAs")
check("TWAS fixed to TWAs and added: TWAs is on the effort list", (s.results.get("TWAs") or {}).get("effort") == "In the list",
      s.results.get("TWAs"))
check("... and TWAs keeps a box where TWAS was", boxed("TWAs", b1), [(x["term"], x["box"]) for x in op.items])
hit = boxed("TWAs", b1)
if hit:
    x = op.items[hit[0]]
    op.clicked(QPointF((x["box"][0] + x["box"][2]) / 2, (x["box"][1] + x["box"][3]) / 2)); app.processEvents()
    check("... a click on it opens its card again", op.bar is not None and op.bar.terms == ["TWAs"],
          getattr(op.bar, "terms", None))
    op.select([]); app.processEvents()

# ---- a misread with other letters (C0NOPS read, CONOPS written)
b2 = edit_add("C0NOPS", "CONOPS")
check("C0NOPS fixed to CONOPS: CONOPS keeps a box where C0NOPS was", boxed("CONOPS", b2),
      [(x["term"], x["box"]) for x in op.items])

# ---- a find edited to a longer term the reading split (18 / SDS)
b3 = edit_add("SDS", "18 SDS")
check("SDS edited to 18 SDS and added: 18 SDS is on the effort list", (s.results.get("18 SDS") or {}).get("effort") == "In the list",
      s.results.get("18 SDS"))
check("... and 18 SDS keeps a box there", boxed("18 SDS", b3), [(x["term"], x["box"]) for x in op.items])

# ---- a longer term the reading holds whole (HDQ-7) is boxed by the reading: no box kept for it
b4 = edit_add("HDQ", "HDQ-7")
check("HDQ edited to HDQ-7, which the reading holds whole: boxed by the reading, nothing kept",
      any(x["term"] == "HDQ-7" and op.visible(i) for i, x in enumerate(op.items)) and not [r for r in AG.drawn(s.ws, PKEY) if r["term"] == "HDQ-7"], AG.drawn(s.ws, PKEY))

# ---- after the page is read again (a new visit), the boxes stay
APV._PICS.pop(PKEY, None)
op.go(PKEY); op.wait(); app.processEvents()
check("the boxes stay when the page is shown again", boxed("TWAs", b1) and boxed("CONOPS", b2) and boxed("18 SDS", b3),
      [(x["term"], x["box"]) for x in op.items])

# ---- Undo takes the box away with the fix
i = next(i for i, x in enumerate(op.items) if x["term"] == "QZT" and op.visible(i))
bq = op.items[i]["box"]
op.select([i]); app.processEvents()
f = op.bar; DD.open_fix(op, f); f.cand.setText("QZTX"); f.fix_add.click(); app.processEvents()
had = bool([r for r in AG.drawn(s.ws, PKEY) if r["term"] == "QZTX"])
op.undo_last(); app.processEvents()
check("Undo of a fix takes its box away again", had and not boxed("QZTX", bq) and not [r for r in AG.drawn(s.ws, PKEY) if r["term"] == "QZTX"],
      (had, AG.drawn(s.ws, PKEY)))

# ---- typed text: a fixed find keeps its mark
key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if "Fixbox_SOW" in str(op.list.item(i).data(0x0100)))
op.go(key); op.wait(); app.processEvents()
check("typed text shows with its finds", op.state == "text" and "QVRP" in [x["term"] for x in op.items], [x["term"] for x in op.items])
i = next(i for i, x in enumerate(op.items) if x["term"] == "QVRP")
span = op.items[i]["span"]
op.select([i]); app.processEvents()
f = op.bar; DD.open_fix(op, f); f.cand.setText("QVRF"); f.fix_add.click(); app.processEvents()
op.select([]); app.processEvents()
check("QVRP fixed to QVRF in typed text: QVRF stays marked where QVRP was", any(x["term"] == "QVRF" and x["span"] == span and op.visible(j)
      for j, x in enumerate(op.items)), [(x["term"], x["span"]) for x in op.items])

print(f"{sum(checks)}/{len(checks)} passed")
hangguard.end(0 if all(checks) else 1)
