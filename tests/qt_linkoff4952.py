"""4.95.2 offscreen (error E2, C1 checkpoint of 2026-11-30): when documents or a new version are added to an open
matrix, linking the pieces to the instructions they concern no longer holds the window. Before, complink.link_items ran
on the window's thread from the read page's last step (0.4 s at 2,500 pieces, 35 s at 25,000). Now a matrix of more than
complink.INLINE pieces is linked on a worker thread, under a cover that says so, and the window's timers keep running;
a smaller matrix is linked in place as before. The links are the same either way. Fictional content (Kestrel)."""
import copy, os, random, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT LINKOFF 4952")
import app_gui as A
import compliance as C, complink as CL, compliance_read as CR, effort as E, pdfmini
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---- the working out alone: the same links, and nothing written until asked
random.seed(7)
WORDS = [f"w{k}" for k in range(400)]


def make(n, file="Big.pdf"):
    out = []
    for i in range(n):
        sec = ".".join(str(random.randint(1, 6)) for _ in range(random.randint(0, 3)))
        out.append({"id": f"K-{i}", "file": file, "key": f"k{i}", "header": "", "page": 1 + i // 40,
                    "type": random.choice(["Instruction", "Evaluation", "SOW", "Format", "Context"]),
                    "section": ("L." + sec) if sec and i % 3 else sec,
                    "text": " ".join(random.choice(WORDS) for _ in range(random.randint(3, 14))),
                    "xrefs": "; ".join(random.choice([f"Section L.{random.randint(1, 6)}.{random.randint(1, 6)}", "Section C",
                                                      f"{random.randint(1, 6)}.{random.randint(1, 6)}"]) for _ in range(random.randint(0, 2)))})
    return out


a = make(1200); b = copy.deepcopy(a)
C.link_items(a)
got = CL.links_of(CL.rows_of(b))
check("links_of on a copy gives link_items' links, item for item", got == [x["links"] for x in a] and any(got))
check("... and writes nothing", all("links" not in x for x in b))
with CL.later() as held:
    C.link_items(b)
check("held, link_items links nothing and notes the list it was asked for", held.items is b and all("links" not in x for x in b))
C.link_items(b)
check("... and links again once let go", [x["links"] for x in b] == got)

# ---- the read page: a large matrix is linked off the window's thread
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
SECL = os.path.join(tmp, "Section_L.pdf")
pdfmini.write(SECL, [["The Offeror shall describe its staffing plan.", "Proposals shall include the staffing plan in Volume I."]], size=9)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
MAIN = threading.current_thread()


def wait(cond, secs=90):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
w.read_page.read([SECL], os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
check("a matrix is open", wait(lambda: w.review is not None and not w.read_page.running()))
M = w.review.M
seen = {"threads": [], "ticks": 0, "cover": []}
real = CL.links_of


def watched(rows):
    seen["threads"].append(threading.current_thread())
    time.sleep(0.6)                                       # long enough to tell a window that is held from one that is not
    return real(rows)


CL.links_of = watched


def tick():
    seen["ticks"] += 1
    ov = getattr(w, "overlay", None)
    seen["cover"].append(bool(ov is not None and ov.isVisible()) and ov.title.text())


def add(n, file):
    """What the read page's last step gets from a read of one more file of n pieces."""
    like = dict(M.items[0])
    items = [dict(like, **x) for x in make(n, file)]
    src = [(file,) + tuple(M.sources[0][1:])] if M.sources and isinstance(M.sources[0], (tuple, list)) else [file]
    seen["threads"].clear(); seen["cover"].clear(); seen["ticks"] = 0
    before = len(M.items)
    t = QTimer(); t.setInterval(20); t.timeout.connect(tick); t.start()
    w.read_page._root = w.ws.root
    w.read_page._finish((items, [], src, []))
    t.stop(); app.processEvents()
    return len(M.items) - before


small = add(300, "Small.pdf")
check("a small matrix: the pieces are added", small >= 300, small)
check("... and linked in place, on the window's thread, as before", seen["threads"] == [MAIN], seen["threads"])
check("... with no cover", not any(seen["cover"]), seen["cover"][:3])
want = real(CL.rows_of(M.items))
check("... every piece has its links", [it.get("links") for it in M.items] == want and any(want))

n = CL.INLINE + 2500
big = add(n, "Big.pdf")
check("a large matrix: the pieces are added", big >= n, big)
check("... and linked off the window's thread", len(seen["threads"]) == 1 and seen["threads"][0] is not MAIN, seen["threads"])
check("... the window's own timers ran meanwhile", seen["ticks"] >= 5, seen["ticks"])
check("... under a cover that says what is happening", any(c and "Linking" in c for c in seen["cover"]), seen["cover"][:5])
check("... which is gone when it is done", getattr(w, "overlay", None) is not None and not w.overlay.isVisible())
want = real(CL.rows_of(M.items))
check("... every piece has the links it would have had", [it.get("links") for it in M.items] == want and any(want))
check("the status line says the pieces were added", "pieces added" in w.statusBar().currentMessage(), w.statusBar().currentMessage())

k = sum(checks)
print(f"QT LINKOFF 4952 {'PASS' if k == len(checks) else 'FAIL'} ({k}/{len(checks)})")
hangguard.end(0 if k == len(checks) else 1)
