"""4.102.1 offscreen (C2 checkpoint of 2026-12-02; error E2's kind): after a read, the check that nothing was missed
no longer holds the window. Before, the read page's last step worked the text check out on the window's thread, twice
(once to add what was missed, once for the status line): 6 to 83 s for a 300-page Section L of 7,500 pieces, by how
its sentences start. Now a matrix of more than compliance_read.INLINE_CHECK pieces is checked on a worker thread, under
a cover that says so, and the window's timers keep running; a smaller matrix is checked in place as before. Either way
it is worked out once when nothing was missed, and the line it writes is the same. Fictional content (Kestrel)."""
import os, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT CHECKOFF 41021")
import app_gui as A
import compliance as C, compliance_read as CR, effort as E, pdfmini
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


SUBJ = ["thermal design", "power system", "attitude control", "data handling", "structure", "propulsion", "ground segment"]
VERB = ["describe", "provide", "identify", "demonstrate", "explain", "submit", "address"]


def big_pages(pages):
    out = []
    for p in range(pages):
        out.append([f"The Offeror shall {VERB[(p + k) % 7]} the {SUBJ[(p * 3 + k) % 7]} for item {p * 30 + k} of the Kestrel bus."
                    for k in range(30)])
    return out


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
SECL = os.path.join(tmp, "Section_L.pdf")
pdfmini.write(SECL, [["The Offeror shall describe its staffing plan.", "Proposals shall include the staffing plan in Volume I."]], size=9)
BIG = os.path.join(tmp, "Statement_of_Work.pdf")
pdfmini.write(BIG, big_pages(24), size=9, lead=20)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
MAIN = threading.current_thread()
MX = os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx")

seen = {"threads": [], "ticks": 0, "cover": []}
real = CR.text_check


def watched(M):
    seen["threads"].append(threading.current_thread())
    seen["on"] = True
    time.sleep(0.6)                                       # long enough to tell a window that is held from one that is not
    seen["on"] = False
    return real(M)


CR.text_check = watched


def tick():                                               # counted only while the check is being worked out
    if not seen.get("on"):
        return
    seen["ticks"] += 1
    ov = getattr(w, "overlay", None)
    seen["cover"].append(bool(ov is not None and ov.isVisible()) and ov.title.text())


def read(path):
    seen["threads"].clear(); seen["cover"].clear(); seen["ticks"] = 0
    t = QTimer(); t.setInterval(20); t.timeout.connect(tick)
    w.statusBar().clearMessage()
    t.start()
    w.read_page.read([path], MX)
    t0 = time.time()
    while not (w.review is not None and w.stack.currentWidget() is w.assign_page and "Text check" in w.statusBar().currentMessage()) \
            and time.time() - t0 < 120:
        app.processEvents(); time.sleep(0.01)
    t.stop(); app.processEvents()
    return w.review.M if w.review is not None else None


check("the line up to which the check is done in place is a number", isinstance(getattr(CR, "INLINE_CHECK", None), int)
      and 100 <= CR.INLINE_CHECK <= 2000, getattr(CR, "INLINE_CHECK", None))
w.open_effort("Kestrel")

# ---- a small matrix: in place, as before, and once
M = read(SECL)
check("a small read makes its matrix", M is not None and 0 < len(M.items) <= 10, M and len(M.items))
check("... its text check is worked out in place, on the window's thread", seen["threads"] and all(t is MAIN for t in seen["threads"]),
      seen["threads"])
check("... once, since nothing was missed", len(seen["threads"]) == 1, len(seen["threads"]))
check("... with no cover", not any(seen["cover"]), seen["cover"][:3])
line = w.statusBar().currentMessage()
check("... and the status line carries its result", CR.text_check_line(real(M)) in line and "Text check: all" in line, line)

# ---- a large matrix: off the window's thread, under a cover, once
w.go("home"); app.processEvents()
M = read(BIG)
n = len(M.items)
check("a large read is added to the matrix", n > getattr(CR, "INLINE_CHECK", 10 ** 9), n)
check("... its text check is worked out off the window's thread", seen["threads"] and all(t is not MAIN for t in seen["threads"]),
      seen["threads"])
check("... once, since nothing was missed", len(seen["threads"]) == 1, len(seen["threads"]))
check("... the window's own timers ran meanwhile", seen["ticks"] >= 5, seen["ticks"])
check("... under a cover that says what is happening", any(c and "nothing was missed" in c for c in seen["cover"]), seen["cover"][:5])
check("... which is gone when it is done", getattr(w, "overlay", None) is not None and not w.overlay.isVisible())
line = w.statusBar().currentMessage()
want = CR.text_check_line(real(M))
check("... the status line says what a check in place says", want in line and "Text check: all" in line, (want, line))
check("... every piece of both files is in the matrix, none added twice", len({it["id"] for it in M.items}) == n
      and {it["file"] for it in M.items} == {"Section_L.pdf", "Statement_of_Work.pdf"}, {it["file"] for it in M.items})

# ---- what was missed is still added, from the one working out
CR.text_check = real
M2 = C.Matrix(os.path.join(tmp, "copy.xlsx"))
M2.items = [dict(it) for it in M.items if it["file"] == "Section_L.pdf"][:1]
M2.sources = [s for s in M.sources if s and s[0] == "Section_L.pdf"]; M2.headings = []
res = real(M2)
check("a matrix that lacks a sentence: the check says so", any(r["missing"] for r in res), res)
got = CR.complete(M2, res) if CR.complete.__code__.co_argcount >= 2 else None
check("complete(M, results) adds what was missed from results already worked out", got == 1 and len(M2.items) == 2, got)
check("... and complete(M) alone still works the check out itself", CR.complete(M2) == 0 and len(M2.items) == 2)

k = sum(checks)
print(f"QT CHECKOFF 41021 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
