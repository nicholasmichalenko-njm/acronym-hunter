"""4.329.1 (Nicholas 2026-12-23 19:59 MT: "the doc I labeled as a program doc is still in program docs but was labeled
automatically as a customer document ... the acronyms work I had done on the doc up to this point didn't come up ...
clicked on select a file and the app completely froze"), offscreen: a program's documents stay on Documents with their
label and their acronym work through the folder check and a restart; work left under a dropped document's earlier number
comes back, copied; a Word document is read off the window's thread. Fictional (Osprey, Kestrel)."""
import os, shutil, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.CONFIG_DIR = os.path.join(A.DATA_DIR, "config"); os.makedirs(A.CONFIG_DIR, exist_ok=True)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DB_FILE = os.path.join(tmp, "db.csv")
import docfolders as F, docxw, draftvols as DVL, effort as E, office_pdf as OP, programdocs as PD, typemarks as T, watch as WA
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import acrselect as SL, adddocs as AD, design as D, programdocpick as PP, programsview as PV
from skqt.mainwin import MainWindow

hangguard.arm("QT PROGRAMKEEPS 4.329.1", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


def _accept(dlg):
    dlg.put.setCurrentIndex(dlg.put.findText("Program Documents"))
    dlg.type.setCurrentIndex(dlg.type.findData("reference"))
    return QDialog.Accepted


AD.AddDialog.exec = _accept
app = QApplication([]); D.apply(app)


def window():
    x = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); x.resize(1500, 950); x.show()
    return x


def pump(n=8):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def idle(t=60):
    end = time.time() + t
    pump()
    while (w.library_page.running() or w.acronym_page.worker is not None) and time.time() < end:
        pump(2)
    pump()


def word(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    d = docxw.Doc(); d.heading("Overview", 1); d.rich([(text, None)]); d.save(p)
    return p


def rows():
    lib = DVL._library(w.ws)
    return [(d["name"], d["id"], T.of(lib, d), F.place_of(lib, d)) for d in lib.all]


def look():
    """The folder check, twice, as the app makes it every few minutes with Documents already seen."""
    w.go("library"); pump()
    for _ in range(2):
        w.watch_now(); idle()


def restart():
    global w
    w.save_now(); w.close_effort(); pump(); w.close()
    w = window(); w.open_effort("Osprey"); pump()


def work():
    s = w.acronym_page.session
    return sorted((t, r.get("Definition")) for t, r in s.effort.rows.items()), sorted(s.results)


w = window()
PV.new_program(w, "Osprey"); pump()
w.go("library")
w.library_page.add([word(os.path.join(tmp, "src", "Osprey Manual.docx"), "The KRT team runs the KSAT link. The KRT is on call.")]); idle()
first = rows()
check("a document added to a program is on its Documents, with the type he gave it", len(first) == 1 and first[0][2] == ["reference"]
      and first[0][3] == "Program Documents", first)

# ---- a document read: never on the window's thread
import acrfix
threads, _check, _places = [], acrfix.check, DVL.places
acrfix.check = lambda *a, **k: (threads.append(("read", threading.current_thread() is threading.main_thread())), _check(*a, **k))[1]
DVL.places = lambda *a, **k: (threads.append(("places", threading.current_thread() is threading.main_thread())), _places(*a, **k))[1]
w.go("acronyms"); pump()
SL.choose(w.acronym_page); idle()
acrfix.check, DVL.places = _check, _places
check("Select a file reads the open Word document off the window's thread, and finds its terms", threads and not any(m for _n, m in threads)
      and {"KRT", "KSAT"} <= set(w.acronym_page.session.results), (threads, sorted(w.acronym_page.session.results)))
w.acronym_page.session.add(["KRT"], "Kestrel Range Team"); w.acronym_page.fill(); w.save_now(); pump()
before = work()

# ---- the folder check and a restart change nothing
look()
check("the folder check leaves a program's document on Documents: the same one, its type as it was", rows() == first, rows())
restart(); look()
check("... and so after a restart", rows() == first, rows())
w.go("acronyms"); pump()
check("... with its acronym work", work() == before and ("KRT", "Kestrel Range Team") in work()[0], work())

# ---- a file put in the folder by hand is a program document, never the customer's
word(os.path.join(w.watch_customer_dir(), "Osprey Memo.docx"), "The KPWR unit feeds the KRT.")
look()
memo = next((r for r in rows() if r[0].startswith("Osprey Memo")), None)
check("a file put into Program Documents by hand comes in with no type: not a Customer document", memo is not None and memo[2] == []
      and memo[3] == "Program Documents", rows())


# ---- what earlier versions did to a program: the document dropped, then added back as the customer's under a new number
def harm(decided=False):
    lib = DVL._library(w.ws)
    d = next(x for x in lib.all if x["name"] == "Osprey Manual")
    path = lib.path_of(lib.latest(d))
    lib.all.remove(d); lib.save()
    w.ws.set(WA.LABELS_DONE, None)                       # a program that 4.329.1 has not looked at yet
    got, _v = lib.add(path, [], doc_name="Osprey Manual", category="customer", role="matrix", dtype="SOW", initial="SOW", role_confirmed=False)
    return d["id"], got["id"]


def tree(folder):
    out = {}
    for r, _d, fs in os.walk(folder):
        for f in fs:
            with open(os.path.join(r, f), "rb") as fh:
                out[os.path.relpath(os.path.join(r, f), folder)] = fh.read()
    return out


PD.set_pick(w.ws, first[0][1]); w.go("overview"); w.save_now(); w.close_effort(); pump()
w.open_effort("Osprey"); pump()
old, new = harm()
kept = tree(PD.folder(w.ws, old))
restart()
PD.set_pick(w.ws, new); w.go("acronyms"); pump()
check("work left under the document's earlier number comes back: its decisions and its finds", work() == before, work())
check("... copied: what was left is as it was, file for file", tree(PD.folder(w.ws, old)) == kept)
look()
now = next(r for r in rows() if r[0] == "Osprey Manual")
check("... and the Customer document label the app gave it goes", now[1] == new and now[2] == [], now)
w.acronym_page.session.add(["KSAT"], "Kestrel Satellite"); w.save_now()
from skqt import acrfast
acrfast.flush(w.acronym_page); PP.fresh(w.acronym_page); pump()
check("... once: a decision made since stays", ("KSAT", "Kestrel Satellite") in work()[0] and ("KRT", "Kestrel Range Team") in work()[0], work()[0])

# ---- it was dropped again (each start did it): the newest work with decisions is the one that comes back
old2, new2 = harm()
restart(); PD.set_pick(w.ws, new2); w.go("acronyms"); pump()
check("dropped twice: the newest work comes back", ("KSAT", "Kestrel Satellite") in work()[0], work()[0])

# ---- the document was read again after the drop, nothing decided: the earlier decisions still come back
lib = DVL._library(w.ws); d = next(x for x in lib.all if x["id"] == new2)
s = w.acronym_page.session
w.go("overview"); w.save_now(); w.close_effort(); pump(); w.open_effort("Osprey"); pump()
_old3, new3 = harm()
p = PD.folder(w.ws, new3); os.makedirs(p)
import workspace as W
W.write_json(os.path.join(p, PD.SLOT), {"format": PD.FORMAT, "name": "Osprey Manual"})
W.write_json(os.path.join(p, "session.json"), {"results": {"KXX": {"category": "Acronym", "locations": [], "count": 1}}})
restart(); PD.set_pick(w.ws, new3); w.go("acronyms"); pump()
check("read again since, with nothing decided: the earlier decisions come back", ("KRT", "Kestrel Range Team") in work()[0], work())

# ---- a decision made since, then the earlier work found: his newest stays, the terms he had not decided again come back
w.go("overview"); w.save_now(); w.close_effort(); pump(); w.open_effort("Osprey"); pump()
old4, new4 = harm()
p = PD.folder(w.ws, new4); os.makedirs(p)
W.write_json(os.path.join(p, PD.SLOT), {"format": PD.FORMAT, "name": "Osprey Manual"})
L = E.EffortList(PD.list_path(p, "Osprey Manual"), "Osprey Manual"); L.add_or_update("KRT", Status=E.IN, Definition="Kestrel Relay Tower"); L.save()
PD._keep_nots(w.ws, dict(PD._nots(w.ws.root) or {}, KZZ=[old4]))
kept4 = tree(PD.folder(w.ws, old4))
restart(); PD.set_pick(w.ws, new4); w.go("acronyms"); pump()
check("decided again since: the newest decision stays, and the others come back", ("KRT", "Kestrel Relay Tower") in work()[0]
      and ("KSAT", "Kestrel Satellite") in work()[0] and tree(PD.folder(w.ws, old4)) == kept4, work()[0])
check("Not a term said in the earlier one is this document's to take back", PD._nots(w.ws.root).get("KZZ") == [new4], PD._nots(w.ws.root))
look(); lib = DVL._library(w.ws)
lib.set_role(new4, "matrix"); lib.set_category(new4, "customer"); lib.doc(new4)["role_by"]["suggested"] = True; lib.save(); restart(); look()
check("a Customer document he labels himself stays one", next(r for r in rows() if r[1] == new4)[2] == ["customer"], rows())

# ---- another document is never given it
other = os.path.join(tmp, "src", "Osprey Guide.docx")
w.go("library"); w.library_page.add([word(other, "The KGD is kept.")]); idle()
g = next(r for r in rows() if r[0] == "Osprey Guide")
PD.set_pick(w.ws, g[1]); w.go("acronyms"); PP.fresh(w.acronym_page); pump()
check("another document starts with none of it", work() == ([], []), work())

n = sum(checks)
print(f"QT PROGRAMKEEPS 43291 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
w.close()
shutil.rmtree(tmp, ignore_errors=True)
hangguard.end(0 if n == len(checks) else 1)
