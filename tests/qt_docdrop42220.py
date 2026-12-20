"""4.222.0 (Nicholas 2026-12-17: "I also ran acros on multiple docs and deleted some from the effort but the acronym
results remained. I need to have those removed upon deletion"), offscreen, on a fictional effort. Three customer
documents put in by File Explorer, read on Acronyms for real, some terms decided; two documents deleted in Documents.
A term only the deleted documents gave leaves Decide and the effort's list, whatever was decided about it; a term
another document has stays, with that document's place and a count that drops; a term added by hand stays. Put back
from the Trash brings the terms, their decisions and their list rows back. Fictional content."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import acrdocpart as P, acrmore as AM, doctrash as T, docxw, draftvols as DVL, effort as E
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import adddocs as AD, docmanage as DM, librarypage as LP
from skqt.mainwin import MainWindow

hangguard.arm("QT DOC DROP 42220", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


AD.AddDialog.exec = lambda self: QDialog.Accepted
LP.IntakeDialog.exec = lambda self: QDialog.Accepted
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)


def wait(cond, secs=120):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def watch():
    w.go("library"); pump()
    w.watch_now(); pump()
    wait(lambda: not w.library_page.running()); pump(20)


LIST = os.path.join(tmp, "Efforts", "Kestrel", "Kestrel_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Kestrel", "path": LIST}); pump()
watch()
cust = w.watch_customer_dir()
for name, term in (("Kestrel SOW", "KSOW"), ("Kestrel PWS", "KPWS"), ("Kestrel IMS", "KIMS")):
    d = docxw.Doc(); d.heading("Section", 1)
    d.rich([(f"The {term} and the KBOTH work together. The {term} is good. The KBOTH is shared.", None)])
    d.save(os.path.join(cust, name + ".docx"))
watch()
check("(three customer documents in Documents)", sorted(x["name"] for x in DVL._library(w.ws).all) == ["Kestrel IMS", "Kestrel PWS", "Kestrel SOW"])

w.go("acronyms"); pump()
ap = w.acronym_page
__import__("pickversion").all_on(w.ws)                     # 4.235.0 (NR2): picked onto Acronyms' list
ap.scan_customer()
wait(lambda: ap.worker is None); pump(30)
s = ap.session
check("read on Acronyms: each document's term and the shared one", all(t in s.results for t in ("KSOW", "KPWS", "KIMS", "KBOTH"))
      and len(s.results["KBOTH"]["locations"]) == 3, {t: d.get("locations") for t, d in s.results.items()})
s.set_status(["KSOW", "KBOTH"], "In the list")
s.set_status(["KPWS"], "Not a term")
AM.add_manual(s, "KHAND", "Acronym", "Kestrel Hand Term", "", ("results",))
s.set_status(["KHAND"], "In the list")
s.save_now()
both_count = s.results["KBOTH"]["count"]
check("(decided: KSOW and KBOTH on the list, KPWS Not a term, KHAND added by hand)",
      all(t in s.effort.rows for t in ("KSOW", "KBOTH", "KPWS", "KHAND")), sorted(s.effort.rows))

w.go("library"); pump()
pg = w.library_page
eids = []
for name in ("Kestrel PWS", "Kestrel SOW"):
    d = next(x for x in pg.lib.all if x["name"] == name)
    eids.append(DM.delete(pg, d, answer=True)); pump()
s = w.acronym_page.session
check("deleted in Documents: a listed term only its document gave leaves Decide", "KSOW" not in s.results, s.results.get("KSOW"))
check("... and leaves the effort's list", "KSOW" not in s.effort.rows, sorted(s.effort.rows))
check("... a Not a term only its document gave leaves both too", "KPWS" not in s.results and "KPWS" not in s.effort.rows)
check("... a term another document has stays on the list, with that document's place only",
      "KBOTH" in s.effort.rows and [x.split(" (")[0] for x in s.results["KBOTH"]["locations"]] == ["Kestrel IMS.docx"],
      s.results.get("KBOTH"))
check("... and its count drops with the places that went", s.results["KBOTH"]["count"] == both_count - 2,
      (both_count, s.results["KBOTH"]["count"]))
check("... a term added by hand stays", "KHAND" in s.effort.rows and "KHAND" in s.results)
check("... the remaining document's own term is untouched", "KIMS" in s.results and s.results["KIMS"]["locations"])
s.save_now()
saved = E.EffortList(LIST, "Kestrel").load()
check("the saved acronym list no longer holds the terms that went", "KSOW" not in saved.rows and "KPWS" not in saved.rows
      and "KBOTH" in saved.rows and "KHAND" in saved.rows, sorted(saved.rows))
part = (T.entry(w.ws, eids[1])["payload"].get("acronyms") or {})
check("the Trash keeps the list row with the document", (part.get("list_rows") or {}).get("KSOW", {}).get("Status") == "In the list",
      part.get("list_rows"))
w.go("acronyms"); pump(20)
check("Decide no longer shows them", not {"KSOW", "KPWS"} & set(w.acronym_page.terms), w.acronym_page.terms)

# ------------------------------------------------------------------ Put back: the terms, decisions and list rows return
w.go("library"); pump()
for eid in reversed(eids):
    DM.restore(w.library_page, eid); pump()
s = w.acronym_page.session
check("put back: the listed term is on the list again, In the list", s.effort.rows.get("KSOW", {}).get("Status") == "In the list"
      and s.results.get("KSOW", {}).get("effort") == "In the list", s.effort.rows.get("KSOW"))
check("... the Not a term is Not a term again", s.effort.rows.get("KPWS", {}).get("Status") == "Not a term"
      and s.results.get("KPWS", {}).get("excluded"), s.results.get("KPWS"))
check("... the shared term has its three places and its count back", len(s.results["KBOTH"]["locations"]) == 3
      and s.results["KBOTH"]["count"] == both_count, s.results.get("KBOTH"))
check("... a term's own count comes back whole", s.results["KSOW"]["count"] >= 2, s.results.get("KSOW"))

# ------------------------------------------------------------------ the part on its own (no Qt): a move does not drop
s2 = s
p = P.part(s2, w.ws, ["Kestrel SOW.docx"])
P.take(s2, w.ws, p)
check("take alone (a move) leaves the list to the mover", "KSOW" in s2.effort.rows and P.left_on_list(s2, p) == ["KSOW"],
      P.left_on_list(s2, p))
P.put(s2, w.ws, p)
check("... and put lays its place back", "Kestrel SOW.docx" in " ".join(s2.results["KSOW"]["locations"]))

ok = all(checks)
print(f"{'PASS' if ok else 'FAIL'}: {sum(checks)} of {len(checks)} checks")
hangguard.end(0 if ok else 1)
