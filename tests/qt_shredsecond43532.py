"""4.353.2 offscreen (open item D59): Shred works out its suggestions for every document, not only the first one opened.
A second document read into the matrix while Shred is open, or while another page is, has its suggested types; what was
already answered on the first stays as it was. Fictional (an Osprey Section L and Section M)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT SHRED SECOND 43532")
import app_gui as A
import docintake as DI, docversions as DV, effort as E, pdfmini, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, shredfocus as SF, shredpick as SP, typechips as TC
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Osprey"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Osprey_Effort_List.xlsx")
L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST)
ws = W.Workspace(W.data_dir_for(LIST), "Osprey")
lib = DV.Library(ws.p("documents")).load()
DOCS = {"Section_L.pdf": ["L.2 PROPOSAL SUBMISSION", "The Offeror shall describe its Integrated Master Schedule (IMS) approach.",
                          "The Offeror shall describe its staffing approach.", "The Offeror shall describe its risk approach."],
        "Section_M.pdf": ["M.2 EVALUATION FACTORS", "The Government will evaluate the realism of the schedule.",
                          "The Government will evaluate the Offeror's staffing approach."],
        "SOW.pdf": ["3.1 REPORTS", "The contractor shall deliver a monthly status report.",
                    "The contractor shall maintain the ground station."]}
for f, lines in DOCS.items():
    p = os.path.join(tmp, f); pdfmini.write(p, [lines], size=9)
    lib.add(p, DI.read(p), doc_name=f[:-4].replace("_", " "), role="matrix", initial=f[0] if f != "SOW.pdf" else "S",
            dtype=f[:-4].replace("_", " "))
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def pick(name):
    """Pick a document in Shred's list, as a person does, and wait for it to open."""
    lab = next(pg.files.itemText(i) for i in range(pg.files.count()) if pg.files.itemText(i).startswith(name))
    pg.files.setCurrentText(lab)
    ok = wait(lambda: not w.read_page.running() and w.review is not None and pg.file == name.replace(" ", "_") + ".pdf")
    app.processEvents()
    return ok


def suggested(f):
    return {it["text"][:40]: TC.suggested(pg, it) for it in w.review.M.items if it.get("file") == f and it.get("type") != "Heading"}


w.open_effort("Osprey"); app.processEvents()
pg = w.assign_page
w.go("assign"); app.processEvents()
check("the first document opens in Shred", pick("Section L"), pg.file)
got = suggested("Section_L.pdf")
check("... each of its pieces has a suggested type", got and all(got.values()), got)
first = next(it for it in w.review.M.items if "Integrated Master" in it["text"])
no = next(it for it in w.review.M.items if "staffing approach" in it["text"])
pg.select(first["id"]); SF.enter(pg); app.processEvents()
pg.reject_suggestion([no]); app.processEvents()
check("one is taken and one is turned down", pg.sg[first["id"]]["state"] == "accepted" and pg.sg[no["id"]]["state"] == "rejected")

check("a second document opens in Shred", pick("Section M"), pg.file)
got = suggested("Section_M.pdf")
check("... each of its pieces has a suggested type too", got and all(got.values()), got)
waiting = pg.shown_here()
check("... and they wait on the page, ready to take", len(waiting) == len(got), (len(waiting), len(got)))
check("... what was answered on the first document stays answered", pg.sg[first["id"]]["state"] == "accepted" and pg.sg[no["id"]]["state"] == "rejected",
      (pg.sg.get(first["id"]), pg.sg.get(no["id"])))
if waiting:
    pg.select(waiting[0]["id"]); n = SF.enter(pg); app.processEvents()
    check("Enter takes a suggestion on the second document", n and w.review.M.items[[x["id"] for x in w.review.M.items].index(waiting[0]["id"])].get("decision"))

w.go("library"); app.processEvents()                         # read while another page is open, then back to Shred
sow = next(d for d in DV.Library(w.ws.p("documents")).load().all if d["name"] == "SOW")
SP.extract_paths(w, [w.library_page.lib.path_of(sow["versions"][-1])], go=False)
wait(lambda: not w.read_page.running() and any(it.get("file") == "SOW.pdf" for it in w.review.M.items))
w.go("assign"); app.processEvents()
check("a third document, read while another page was open, opens in Shred", pick("SOW"), pg.file)
got = suggested("SOW.pdf")
check("... each of its pieces has a suggested type", got and all(got.values()), got)

n = sum(checks)
print(f"QT SHRED SECOND 43532 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
