"""4.102.6 offscreen (open item B23, fourth of its fix releases; error E2's kind): replacing a document's file no
longer holds the window. Before, docmanage.replace_file did all of it on the window's thread: the new file read for
its sentences (docreplace.replace), and then, when Documents showed the document again, every page of the new file
read for its status panel (pagesent.read): about 2.5 s for 300 pages on the build PC. Now both are done on a worker
thread under a cover that says the file is being replaced, and the window's timers keep running. Read it again (the
file edited where it sits) goes the same way. What is kept, what goes to the Trash and what the shred then reads are
the same. Fictional content (Kestrel)."""
import os, shutil, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT REPLACEOFF 41026")
import app_gui as A
import docintake as DI, docversions as DV, doctrash as T, effort as E, pagesent as PS, pdfmini
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as theme, docmanage as DM
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def pdf(path, extra="", drop=False):
    pages = [[f"L.{p + 1}.{k + 1} The Offeror shall describe the staffing plan for task {p}-{k}{extra if k == 5 else ''}."
              for k in range(8) if not (drop and p == 5 and k == 7)] for p in range(6)]
    pdfmini.write(path, pages, size=9, lead=13)
    return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CD, solicitation="KES-26-R-0001")
src = os.path.join(tmp, "src"); os.makedirs(src)
V1 = pdf(os.path.join(src, "Section_L.pdf"))
NEW = pdf(os.path.join(tmp, "Section_L_edited.pdf"), " and the revised delivery dates", drop=True)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
MAIN = threading.current_thread()


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def close_dialogs():
    for d in app.topLevelWidgets():
        if isinstance(d, QDialog) and d.isVisible():
            d.reject()
    dlg = getattr(lp, "last_summary", None)
    if dlg is not None and hasattr(dlg, "done_now"):
        try:
            dlg.done_now()
        except Exception:  # noqa: BLE001
            pass


w.open_effort("Kestrel"); w.go("library"); app.processEvents()
lp = w.library_page
lp.add(paths=[V1], choices={"Section_L.pdf": {"part_of": "Solicitation", "arrived_as": "Final RFP", "arrived_on": "2026-11-02",
                                                "initial": "L", "type": "Section L"}})
check("the document is added", wait(lambda: lp.worker is None) and len(lp.lib.docs) == 1)
close_dialogs()
MX = os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx")
doc = lp.lib.docs[0]
FILE = lp.lib.path_of(lp.lib.latest(doc))
w.read_page.read([FILE], MX)
check("it is read into the matrix", wait(lambda: w.review is not None and not w.read_page.running()))
M = w.review.M
n0 = len([it for it in M.items if it.get("header") != "Yes"])
M.items[3]["decision"] = "Keep"
keep_id, keep_text = M.items[3]["id"], M.items[3]["text"]
w.go("library"); app.processEvents()

# Each read is made to take HOLD seconds, so a window that waits for one is held at least that long. LIMIT sits just
# under it. (4.329.0: 0.5 and 0.45 before; drawing Documents again takes 0.25 to 0.36 s of its own on the build PC, and
# a busy moment there took it to 0.64 with nothing held.)
HOLD, LIMIT = 1.0, 0.9
seen = {"sents": [], "pages": [], "late": [], "cover": []}
real_sents, real_pages = DI.read, PS.read


def watched_sents(path, *a, **k):
    seen["sents"].append(threading.current_thread()); time.sleep(HOLD)     # long enough to tell a held window from one that is not
    return real_sents(path, *a, **k)


def watched_pages(path, *a, **k):
    seen["pages"].append(threading.current_thread()); time.sleep(HOLD)
    return real_pages(path, *a, **k)


DI.read, PS.read = watched_sents, watched_pages
last = [0.0]


def tick():
    now = time.perf_counter(); seen["late"].append(now - last[0]); last[0] = now
    ov = getattr(w, "overlay", None)
    seen["cover"].append(bool(ov is not None and ov.isVisible()) and (ov.title.text(), ov.detail.text()))


said = []
status = w.status
w.status = lambda text, *a, **k: (said.append(text), status(text, *a, **k))[1]


def timed(act):
    for k in seen:
        seen[k].clear()
    w.toast("A note that is still showing")                 # as in real use (4.102.2)
    t = QTimer(); t.setInterval(20); t.timeout.connect(tick); t.start(); last[0] = time.perf_counter()
    res = act()
    for _ in range(25):                                     # half a second more: Documents is drawn again by then
        app.processEvents(); time.sleep(0.02)
    tick(); t.stop()
    return res


def held():
    return max(seen["late"] or [0.0])


# ---- Replace the file...
doc = lp.lib.doc(doc["id"])
res = timed(lambda: DM.replace_file(lp, doc, path=NEW))
check("replacing gives back the document and its version", isinstance(res, dict) and res.get("version", {}).get("id") == doc["versions"][-1]["id"], res)
check("the new file's sentences were read off the window's thread", len(seen["sents"]) == 1 and seen["sents"][0] is not MAIN, seen["sents"])
check("its pages were read off the window's thread", seen["pages"] and all(t is not MAIN for t in seen["pages"]), seen["pages"])
check("the window answered throughout", held() < LIMIT, round(held(), 2))
covers = [c for c in seen["cover"] if c]
check("under a cover that says the file is being replaced", any("Replacing" in c[0] and doc["name"] in c[1] for c in covers), covers[:2])
check("... which is gone when it is done", getattr(w, "overlay", None) is not None and not w.overlay.isVisible())
lib = DV.Library(w.ws.p("documents")).load()
v = lib.latest(lib.doc(doc["id"]))
check("it is the same document and version, now with the new file's fingerprint",
      len(lib.docs) == 1 and len(lib.docs[0]["versions"]) == 1 and v["sha256"] == DV.sha256(NEW) and v.get("replaced"), v.get("sha256"))
check("the file in the effort is the new one, under the old name", DV.sha256(FILE) == DV.sha256(NEW) and os.path.basename(FILE) == "Section_L.pdf")
trash = T.entries(w.ws) if hasattr(T, "entries") else T.load(w.ws)
check("the old file is in the Trash", any("replaced" in str(e.get("kind", "")) for e in trash), [e.get("kind") for e in trash][:4])
check("the status line said so", any("the file is replaced" in x for x in said), said[-3:])
check("the shred reads it again", wait(lambda: not w.read_page.running() and not lib_flag()) if (lib_flag := lambda: DV.Library(w.ws.p("documents")).load().latest(DV.Library(w.ws.p("documents")).load().docs[0]).get("reread")) else False)
M = w.review.M
mine = [it for it in M.items if it.get("header") != "Yes"]
kept = next((it for it in mine if it["id"] == keep_id), None)
check("... a sentence that stayed keeps its piece and its decision", kept is not None and kept.get("decision") == "Keep" and kept["text"] == keep_text, kept)
check("... changed sentences keep their pieces with the new words", sum(1 for it in mine if "revised delivery dates" in it["text"]) == 6
      and len(mine) == n0 - 1, (sum(1 for it in mine if "revised delivery dates" in it["text"]), len(mine), n0))

# ---- Read it again (the file was edited where it sits)
EDIT = pdf(os.path.join(tmp, "edit.pdf"), " and the revised delivery schedule")
shutil.copy2(EDIT, FILE)
doc = lp.lib.doc(doc["id"]) if lp.lib.doc(doc["id"]) else doc
w.go("library"); app.processEvents()
res = timed(lambda: DM.read_again(lp, lp.lib.doc(doc["id"])))
check("reading an edited file again: off the window's thread too", isinstance(res, dict) and len(seen["sents"]) == 1 and seen["sents"][0] is not MAIN
      and all(t is not MAIN for t in seen["pages"]), (res is not None, seen["sents"], seen["pages"]))
check("... the window answered throughout", held() < LIMIT, round(held(), 2))
check("... under a cover that says it is being read again", any("Reading" in c[0] for c in seen["cover"] if c), [c for c in seen["cover"] if c][:2])
check("... and the shred reads it again", wait(lambda: not w.read_page.running())
      and wait(lambda: sum(1 for it in w.review.M.items if "revised delivery schedule" in it["text"]) == 6, 30))

DI.read, PS.read = real_sents, real_pages

k = sum(checks)
print(f"QT REPLACEOFF 41026 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
