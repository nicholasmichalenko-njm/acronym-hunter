"""4.187.8 (Nicholas 2026-12-14: "if I delete stuff from an effort and reupload them to the effort folder or delete an
effort and point to an existing effort folder, it should know how to handle any number of file deletions"; his card the
same day: "Bring back what was decided"), offscreen, on fictional efforts made the way he makes them (New effort, its
starter folders, files put in by File Explorer). A draft deleted in Documents and put back in its folder in the same
sitting is added by itself again, as a draft, and takes back its finds, their decisions and its readings; a customer's
document put back under another name takes back its finds under that name; a file moved to another folder is
followed, not reported missing; Acronyms' Add a file... puts a new file through Documents' Add documents window and
reads a draft as a draft; a new effort made in a folder that already holds one offers to open it. Fictional content."""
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
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import acrchecks as AK, acrpages as AG, docfolders as F, doctrash as T, docxw, draftread as DR, draftvols as DVL, effortarchive as EA
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import adddocs as AD, docmanage as DM, librarypage as LP
from skqt.mainwin import MainWindow

hangguard.arm("QT PUT BACK 41878", 600)
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "", flush=True)


ASKED = []


def _accept(dlg):                                   # the Add documents window: accepted as it is set, said what it offered
    ASKED.append([(os.path.basename(dlg.plan[r]["path"]), dlg.type_of(r), dlg.place_of(r)) for r in range(len(dlg.rows))])
    PLACES[:] = [dlg.all_fol.itemText(i) for i in range(dlg.all_fol.count())]
    return QDialog.Accepted


PLACES = []


AD.AddDialog.exec = _accept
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
    f = w.watch_now(); pump()
    wait(lambda: not w.library_page.running()); pump(20)
    return f


def word(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    d = docxw.Doc(); d.heading("Technical Volume", 1); d.rich([(text, None)]); d.save(p)
    return p


def lib():
    return DVL._library(w.ws)


EDIR = os.path.join(tmp, "Efforts", "Kestrel")
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Kestrel", "path": LIST}); pump()
root = os.path.dirname(w.effort_path)


def own_folders():
    """DF1: Drafts and Reference are no longer made by the app; his own folders, given their types on Documents."""
    import docfolders as DFO, typemarks as TMK
    L0 = lib()
    for n in ("Drafts", "Reference"):
        DFO.new_folder(L0, "", n); TMK.set_folder_type(L0, n, TMK.OLD_STARTERS[n])


own_folders()
watch()                                             # the effort's folder, checked once: nothing from before

# ------------------------------------------------------------------ a draft, put in its folder, read, decided
src = word(os.path.join(tmp, "src", "Kestrel Tech Draft.docx"), "The KTRA works with the KBRV. " * 4)
draft = os.path.join(root, "Drafts", "Kestrel Tech Draft.docx")
shutil.copy(src, draft)
watch()
L = lib()
d = next((x for x in L.all if x.get("draft")), None)
check("a Word file put in Drafts is added by itself, as a draft", d is not None and F.place_of(L, d) == "Drafts", [x.get("name") for x in L.all])
DID, VID = d["id"], d["versions"][0]["id"]
VOL = next(r["volume"] for r in DVL.drafts(w.ws, None) if r.get("doc") == DID)
w.go("acronyms"); pump()
ap = w.acronym_page
s = ap.session
s.results["KTRA"] = {"category": "Acronym", "count": 1, "locations": [f"{DVL.FROM}: {VOL}"], "definitions": ["Kestrel Track Radar"],
                     "selected_definition": "Kestrel Track Radar", "status": "", "in_db": False, "excluded": False, "from_drafts": [VOL]}
s.results["KBRV"] = {"category": "Acronym", "count": 1, "locations": [f"{DVL.FROM}: {VOL}"], "definitions": [], "selected_definition": "",
                     "status": "", "in_db": False, "excluded": False, "from_drafts": [VOL]}
s.exclude(["KBRV"])
AK.add(w.ws, VOL, {"at": "2026-12-14T10:00:00", "file": os.path.basename(draft), "terms": {"KTRA": {"text": 1}, "KBRV": {"text": 1}},
                   "figures": {}, "unread": [], "figure_info": {}}, doc=DID, version=VID)
DR.mark(w.ws, {"doc": DID, "version": VID, "volume": VOL, "n": 1}, at="2026-12-14T10:00:00")
s.save_now(); ap.fill(); pump()
decided = AG.state_of(s.results["KBRV"])

# ------------------------------------------------------------------ deleted in Documents, then put back in the same sitting
w.go("library"); pump()
pg = w.library_page
eid = DM.delete(pg, pg.lib.doc(DID), answer=True); pump()
check("deleted in Documents: the draft, its finds and its readings go to the Trash", eid and lib().doc(DID) is None
      and "KTRA" not in s.results and AK.history(w.ws, VOL) == [] and not os.path.exists(draft), list(s.results))
shutil.copy(src, draft)
f = watch()
L = lib()
check("put back in Drafts in the same sitting: added by itself, not only offered", not f.get("new") and len(L.all) == 1, f.get("new"))
d = L.doc(DID)
check("... it is the same document again, a draft, in Drafts", d is not None and d.get("draft") and F.place_of(L, d) == "Drafts"
      and L.path_of(L.latest(d)) == draft, [(x["id"], x.get("draft")) for x in L.all])
s = w.acronym_page.session
check("... its finds are back, each with what was decided", s.results.get("KTRA", {}).get("selected_definition") == "Kestrel Track Radar"
      and "KBRV" in s.results and AG.state_of(s.results["KBRV"]) == decided, (s.results.get("KTRA"), s.results.get("KBRV")))
check("... its reading is back for Changes, and which version was read", [c.get("version") for c in AK.history(w.ws, VOL)] == [VID]
      and DR.read_of(w.ws, DID).get("version") == VID, AK.history(w.ws, VOL))
check("... the Trash no longer holds it, and no second copy is left in Drafts", T.entry(w.ws, eid) is None
      and sorted(os.listdir(os.path.join(root, "Drafts"))) == ["Kestrel Tech Draft.docx"], os.listdir(os.path.join(root, "Drafts")))

# ------------------------------------------------------------------ the customer's document, put back under another name
cust = w.watch_customer_dir()
sow_src = word(os.path.join(tmp, "src", "Kestrel SOW.docx"), "The KSOW is the work. " * 4)
sow = os.path.join(cust, "Kestrel SOW.docx")
shutil.copy(sow_src, sow)
watch()
L = lib()
sd = next(x for x in L.all if x.get("category") == "customer")
check("(the customer's document is in Documents)", L.path_of(L.latest(sd)) == sow)
s.results["KSOW"] = {"category": "Acronym", "count": 1, "locations": ["Kestrel SOW.docx (p. 1)"], "definitions": ["Kestrel Statement of Work"],
                     "selected_definition": "Kestrel Statement of Work", "status": "", "in_db": False, "excluded": False}
s.save_now()
w.go("library"); pump()
DM.delete(w.library_page, w.library_page.lib.doc(sd["id"]), answer=True); pump()
check("(deleted: its find leaves)", "KSOW" not in w.acronym_page.session.results)
again = os.path.join(cust, "Kestrel SOW (2).docx")
shutil.copy(sow_src, again)
watch()
L = lib()
sd2 = L.doc(sd["id"])
s = w.acronym_page.session
check("put back under another name: the same document, its file the new one", sd2 is not None and L.path_of(L.latest(sd2)) == again
      and len([x for x in L.all if x.get("category") == "customer"]) == 1, [(x["name"], x["id"]) for x in L.all])
check("... its find is back with its meaning, found in the file by its new name",
      s.results.get("KSOW", {}).get("locations") == ["Kestrel SOW (2).docx (p. 1)"]
      and s.results["KSOW"]["selected_definition"] == "Kestrel Statement of Work", s.results.get("KSOW"))

# ------------------------------------------------------------------ an edited file is not the same file: read fresh
edited = word(os.path.join(tmp, "src", "Kestrel Notes.docx"), "The KNOTE. " * 4)
shutil.copy(edited, os.path.join(root, "Reference", "Kestrel Notes.docx"))
watch()
nd = next(x for x in lib().all if x["name"].startswith("Kestrel Notes"))
w.go("library"); pump()
DM.delete(w.library_page, w.library_page.lib.doc(nd["id"]), answer=True); pump()
word(os.path.join(root, "Reference", "Kestrel Notes.docx"), "The KNOTE and more. " * 4)
watch()
L = lib()
check("an edited file put back is a new document, and the deleted one stays in the Trash",
      any(x["name"].startswith("Kestrel Notes") for x in L.all) and L.doc(nd["id"]) is None
      and any((e.get("payload") or {}).get("doc", {}).get("id") == nd["id"] for e in T.entries(w.ws)))

# ------------------------------------------------------------------ put back through Add documents, from outside the effort
w.go("library"); pump()
DM.delete(w.library_page, w.library_page.lib.doc(DID), answer=True); pump()
check("(the draft deleted again)", lib().doc(DID) is None and "KTRA" not in w.acronym_page.session.results)
_plain = AD.AddDialog.exec
AD.AddDialog.exec = lambda dlg: (SAID.append(dlg.rows[0]["what"].currentText()), _accept(dlg))[1]
SAID = []
w.library_page.add([src]); pump()
wait(lambda: not w.library_page.running()); pump(20)
AD.AddDialog.exec = _plain
L = lib()
d = L.doc(DID)
check("the Add documents window says it comes back, not a new version of a look-alike", SAID and SAID[0].startswith("Comes Back: Kestrel Tech")
      and ASKED[-1][0][2] == "Drafts", (SAID, ASKED[-1:]))
check("put back by Add documents from another folder: the same draft, in Drafts, one file there", d is not None and d.get("draft")
      and F.place_of(L, d) == "Drafts" and sorted(os.listdir(os.path.join(root, "Drafts"))) == ["Kestrel Tech Draft.docx"],
      (d and L.path_of(L.latest(d)), os.listdir(os.path.join(root, "Drafts"))))
check("... with what was decided", w.acronym_page.session.results.get("KTRA", {}).get("selected_definition") == "Kestrel Track Radar"
      and DR.read_of(w.ws, DID).get("version") == VID)

# ------------------------------------------------------------------ a file moved to another folder: followed
moved = os.path.join(root, "Reference", "Kestrel Tech Draft.docx")
shutil.move(draft, moved)
f = watch()
L = lib()
check("a file moved to another folder: not missing, not offered, and the document follows it",
      not f.get("missing") and not f.get("new") and L.path_of(L.latest(L.doc(DID))) == moved and len(L.all) == 3,
      (f.get("missing"), f.get("new"), L.path_of(L.latest(L.doc(DID)))))
shutil.move(moved, draft)
watch()

# ------------------------------------------------------------------ Acronyms' Add a file...: through Documents, read by type
w.go("acronyms"); pump()
ap = w.acronym_page
read = []
from skqt import acrdecidetab as ADT
ADT.read_drafts = lambda page: read.append("drafts") or []
ASKED.clear()
fresh = word(os.path.join(tmp, "src", "Management Plan.docx"), "The KMGT plan for the work. " * 4)
_orig_accept = AD.AddDialog.exec
AD.AddDialog.exec = lambda dlg: (dlg.rows[0]["typ"].pick("draft"), _accept(dlg))[1]
got = ap.pick_files([fresh])
check("Add a file... on an effort's Acronyms: a file not in Documents goes through Add documents", got == "documents"
      and w.stack.currentWidget() is w.library_page)
wait(lambda: not w.library_page.running() and w.stack.currentWidget() is ap); pump(20)
AD.AddDialog.exec = _orig_accept
L = lib()
md = next((x for x in L.all if x["name"].startswith("Management Plan")), None)
check("... the window asked for it; picked as a Draft, it is one of our drafts in Documents", ASKED and md is not None and md.get("draft"),
      (ASKED, md))
check("... the window offers every folder of the effort, the base folder 01_proposal too (the older window's list had no such entry)",
      "01_Proposal" in PLACES and "Drafts" in PLACES, PLACES)
check("... and Acronyms opens again and reads it as a draft, not with the customer's files", w.stack.currentWidget() is ap
      and read == ["drafts"] and fresh not in ((ap.session.last_scan or {}).get("paths") or []), (read, ap.session.last_scan))
read.clear()
check("a draft already in Documents is read as a draft at once", ap.pick_files([fresh]) == "drafts" and read == ["drafts"], read)

# ------------------------------------------------------------------ a new effort made where an effort already is
w.close_effort(); pump()
EA.archive(w.efforts, "Kestrel"); EA.delete(w.efforts, "Kestrel"); w.fill_efforts(); pump()
OSP = os.path.join(EDIR, "Osprey_Effort_List.xlsx")
got = w.settings_page.new_effort({"name": "Osprey", "path": OSP, "existing": "cancel"}); pump()
check("a new effort in a folder with another effort asks first; Cancel makes nothing", got is None and not os.path.exists(OSP)
      and w.efforts.names() == [], w.efforts.names())
got = w.settings_page.new_effort({"name": "Osprey", "path": OSP, "existing": "open"}); pump()
check("... Open it: the effort already there opens, with its documents and decisions", got == "Kestrel" and w.effort_name == "Kestrel"
      and not os.path.exists(OSP) and lib().doc(DID) is not None and "KTRA" in w.acronym_page.session.results, (got, w.effort_name))
got = w.settings_page.new_effort({"name": "Osprey", "path": OSP, "existing": "new"}); pump()
check("... while it is on the list, a new effort beside it is not made", got is None and not os.path.exists(OSP))
w.close_effort(); EA.archive(w.efforts, "Kestrel"); EA.delete(w.efforts, "Kestrel"); w.fill_efforts(); pump()
got = w.settings_page.new_effort({"name": "Osprey", "path": OSP, "existing": "new"}); pump()
own_folders()
check("... Start a new effort here: it is made, and the files already in the folders are added by themselves",
      got == "Osprey" and os.path.isfile(OSP), got)
watch()
L = lib()
check("... a draft in Drafts comes in as a draft, a file in Reference for reference",
      any(x.get("draft") for x in L.all) and any(x["name"].startswith("Kestrel Notes") for x in L.all), [(x["name"], x.get("draft")) for x in L.all])

ok = all(checks)
print(f"{'PASS' if ok else 'FAIL'}: {sum(checks)} of {len(checks)} checks")
hangguard.end(0 if ok else 1)
