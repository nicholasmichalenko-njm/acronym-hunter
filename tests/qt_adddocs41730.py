"""4.173.0 offscreen (step DH4 of claude/stationkeeper-documents-hub-direction.md; Nicholas's card answer D4 of
2026-12-10: "As pictured, plus customer details"). Add documents has one top line, Put in and Type, for every file; the
folder fills in the type; Part of and Arrived as show only while a file is a Customer document. A row says New document
or a new version, and its Type and Folder in words until that row differs. A row asks only what its type needs. Files
dropped on a folder open the window with Put in set to it. After the add each file is in its folder with its type.
Fictional (Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import deliverables as DL, docfolders as F, docintake as DI, docxw, effortfolders as EF, effortrec as RR, pdfmini, typemarks as T
from PySide6.QtCore import QMimeData, QUrl, Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import adddocs as AD
from skqt import design as D
from skqt import doctree as DT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def wait(cond, secs=60):
    t0 = time.time()
    while time.time() - t0 < secs and not cond():
        app.processEvents(); time.sleep(0.02)
    return cond()


def pdf(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True); pdfmini.write(path, [lines], size=9); return path


def docx(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = docxw.Doc(); [d.para(x) for x in lines]; d.save(path); return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
root = EF.root(w.effort_path)
w.go("library"); app.processEvents()
pg = w.library_page; pg.refresh(); app.processEvents()
lib = pg.lib
for _n, _k in T.OLD_STARTERS.items():                    # DF1: no longer made by the app; his own folders, given their types
    F.new_folder(lib, "", _n); T.set_folder_type(lib, _n, _k)
pg.fill_tree()
CUST = F.rel(lib, EF.folder(LIST, "customer", make=False))
os.makedirs(os.path.join(root, CUST, "Amendment 0001"))
rec = RR.Record(w.ws.root)
d_form = DL.add(rec, "Pricing Form", kind="Form"); DL.get(rec, d_form)["shred_kind"] = "form"; rec.save()

IN = os.path.join(tmp, "inbox")
P_RFP = pdf(os.path.join(IN, "Heron RFP.pdf"), ["L.1 GENERAL", "The offeror shall submit two volumes."])
P_VOL = docx(os.path.join(IN, "Heron Vol 1 Technical.docx"), ["1.0 Approach", "Our relay crew operates the northern stations."])
P_FORM = pdf(os.path.join(IN, "Heron Pricing Form.pdf"), ["Pricing form", "Enter the price for each line item."])
P_NOTE = pdf(os.path.join(IN, "Heron notes.pdf"), ["Notes", "Background for the team."])
P_HERE = pdf(os.path.join(root, "To redline", "Heron teaming agreement.pdf"), ["Teaming agreement", "The parties agree to bid together."])


def window(paths, put_in=None, vols=("Volume I Technical", "Volume II Cost")):
    plan = DI.plan(pg.lib, list(paths), DI.read)
    return AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), put_in, vols), plan


def row(dlg, path):
    return [os.path.basename(e["path"]) for e in dlg.plan].index(os.path.basename(path))


# ------------------------------------------------------------------ the window (4.337.0: its own checks are in qt_addcard43370)
dlg, plan = window([P_RFP, P_VOL, P_FORM, P_NOTE, P_HERE], put_in=CUST + "/Amendment 0001")
dlg.show(); app.processEvents()
rR, rV, rF, rN, rH = (row(dlg, p) for p in (P_RFP, P_VOL, P_FORM, P_NOTE, P_HERE))
W = dlg.rows
check("a row's folder is the one asked for, in words, and its type is that folder's", W[rR]["fol"].currentText() == CUST + " / Amendment 0001"
      and W[rR]["typ"].currentText() == "Customer Doc")
check("a file already in the effort's folder stays where it is and takes that folder's type", W[rH]["fol"].currentText() == "To redline"
      and not W[rH]["fol"].isEnabled() and dlg.place_of(rH) == "To redline" and dlg.type_of(rH) == "redline" and "stays" in W[rH]["fol"].toolTip())
check("... a Redline asks which deliverable, with New Deliverable last", W[rH]["deliv"].isVisibleTo(dlg)
      and W[rH]["deliv"].itemText(W[rH]["deliv"].count() - 1) == "New Deliverable" and not W[rH]["stage"].isVisibleTo(dlg))
W[rV]["typ"].pick("draft"); W[rV]["fol"].pick("Drafts"); app.processEvents()
W[rV]["vol"].setCurrentIndex(W[rV]["vol"].count() - 1)
got = dlg._vol_picked(rV, "Volume III Past Performance")
check("New Volume... takes a name, and every row can pick it from then on", got == "Volume III Past Performance"
      and W[rV]["vol"].currentData() == got and W[rF]["vol"].findData(got) > 0 and W[rV]["vol"].itemText(W[rV]["vol"].count() - 1) == "New Volume...")
W[rF]["typ"].pick("fill"); app.processEvents()
check("a type picked takes the row to that type's folder; the app's suggested deliverable is first", dlg.type_of(rF) == "fill"
      and W[rF]["deliv"].currentData() == d_form and "(suggested)" in W[rF]["deliv"].currentText(), W[rF]["deliv"].currentText())
W[rF]["fol"].pick("Forms and files to submit")
W[rN]["typ"].pick("draft"); app.processEvents()
probs = dlg.problems()
check("a Draft must be a Word file: said on the row and before adding", W[rN]["says"].isVisibleTo(dlg) and "Word file" in W[rN]["says"].text()
      and any("Heron notes.pdf" in p and "Word file" in p for p in probs), probs)
W[rN]["typ"].pick("reference"); W[rN]["fol"].pick("Reference"); app.processEvents()
check("whose a document is comes from its type and folder", dlg.category(rR) == "customer" and dlg.category(rV) == "ours"
      and dlg.category(rF) == "ours" and dlg.category(rN) == "ours" and dlg.category(rH) == "ours",
      [dlg.category(r) for r in (rR, rV, rF, rN, rH)])
dlg.close()

# ------------------------------------------------------------------ the add, through the page
seen = {}


def answer(d):
    r = {os.path.basename(e["path"]): k for k, e in enumerate(d.plan)}
    seen["put"], seen["type"] = d.first, d.first_type
    d.rows[r["Heron RFP.pdf"]]["fol"].pick(CUST + "/Amendment 0001")
    d.rows[r["Heron Vol 1 Technical.docx"]]["typ"].pick("draft"); d.rows[r["Heron Vol 1 Technical.docx"]]["fol"].pick("Drafts")
    v = d.rows[r["Heron Vol 1 Technical.docx"]]["vol"]; v.setCurrentIndex(v.count() - 1)
    d._vol_picked(r["Heron Vol 1 Technical.docx"], "Volume I Technical")
    d.rows[r["Heron Pricing Form.pdf"]]["typ"].pick("fill"); d.rows[r["Heron Pricing Form.pdf"]]["fol"].pick("Forms and files to submit")
    d.rows[r["Heron notes.pdf"]]["typ"].type_in("Outline Notes"); d.rows[r["Heron notes.pdf"]]["fol"].pick("Reference")
    seen["problems"] = d.problems()
    QDialog.accept(d)
    return QDialog.Accepted


AD.AddDialog.exec = lambda self: answer(self)
DT.pick(pg, "p:Reference") if DT.find(pg, "p:Reference") else None
app.processEvents()
pg.add([P_RFP, P_VOL, P_FORM, P_NOTE, P_HERE])
check("Add Documents opened with every file set to the folder that is open, its type filled in", wait(lambda: "put" in seen) and seen["put"] == "Reference"
      and seen["type"] == "reference", seen)
check("the files were added", wait(lambda: not pg.running() and pg.lib is not None and len(pg.lib.all) == 5), (seen.get("problems"), pg.lib and len(pg.lib.all)))


def doc(name):
    return next((d for d in pg.lib.all if d["name"].lower().startswith(name.lower())), None)


def where(name):
    return F.place_of(pg.lib, doc(name))


def on_disk(name):
    d = doc(name)
    return os.path.isfile(pg.lib.path_of(d["versions"][-1])) and F.rel(pg.lib, os.path.dirname(pg.lib.path_of(d["versions"][-1])))


check("each file is in the folder picked for it, on disk", where("Heron RFP") == CUST + "/Amendment 0001" == on_disk("Heron RFP")
      and where("Heron Vol 1") == "Drafts" == on_disk("Heron Vol 1") and where("Heron Pricing") == "Forms and files to submit"
      and where("Heron notes") == "Reference" and where("Heron teaming") == "To redline",
      [(d["name"], F.place_of(pg.lib, d)) for d in pg.lib.all])
check("... with the type picked for it", T.of(pg.lib, doc("Heron RFP")) == ["customer"] and T.of(pg.lib, doc("Heron Vol 1")) == ["draft"]
      and T.of(pg.lib, doc("Heron Pricing")) == ["fill"] and T.of(pg.lib, doc("Heron notes")) == ["own:Outline Notes"]
      and T.of(pg.lib, doc("Heron teaming")) == ["redline"], [(d["name"], T.of(pg.lib, d)) for d in pg.lib.all])
check("... no copy is left where the app used to put it", not any(os.path.isfile(os.path.join(dp, f)) for dp, _dn, fn in os.walk(os.path.join(root, "Library")) for f in fn),
      [os.path.join(dp, f) for dp, _dn, fn in os.walk(os.path.join(root, "Library")) for f in fn])
check("the customer's document has its initial, its kind and its release", doc("Heron RFP").get("initial") and doc("Heron RFP").get("type")
      and doc("Heron RFP")["versions"][-1].get("arrived_as"), (doc("Heron RFP").get("initial"), doc("Heron RFP").get("type"), doc("Heron RFP")["versions"][-1]))
check("the draft keeps the volume it is a draft of", doc("Heron Vol 1").get("volume") == "Volume I Technical" and doc("Heron Vol 1").get("draft") is True,
      doc("Heron Vol 1").get("volume"))
rec = RR.Record(w.ws.root)
import docreturn as DR
check("the form is the file of the deliverable picked; the one to redline has a new one", (DR.tile_of(rec, doc("Heron Pricing")["id"], "fill") or {}).get("id") == d_form
      and DR.tile_of(rec, doc("Heron teaming")["id"], "redline") is not None)
check("a type picked in the window reads as the person's own (a folder's type does not replace it later)", T.given(pg.lib, doc("Heron notes"))
      and not (doc("Heron RFP").get("role_by") or {}).get("suggested", True))

# ------------------------------------------------------------------ the same file again, and a new version
P_RFP2 = pdf(os.path.join(IN, "Heron RFP Amendment 0001.pdf"), ["L.1 GENERAL", "The offeror shall submit three volumes.", "L.2 Each volume is bound separately."])
P_VOL2 = docx(os.path.join(IN, "Heron Vol 1 Technical v2.docx"), ["1.0 Approach", "Our relay crew operates the northern stations.", "1.1 Staffing is by shift."])
plan = DI.plan(pg.lib, [P_RFP, P_RFP2, P_VOL2], DI.read)
for e in plan:                                     # the app's own match, made certain for the test
    if e["path"] == P_RFP2:
        e["cands"] = [(doc("Heron RFP"), 1.0, "its name")]; e["choice"], e["doc"] = "version", doc("Heron RFP")["id"]
    if e["path"] == P_VOL2:
        e["cands"] = [(doc("Heron Vol 1"), 1.0, "its name")]; e["choice"], e["doc"] = "version", doc("Heron Vol 1")["id"]
dlg = AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), "Reference", ())
dlg.show(); app.processEvents()
r0, r1, r2 = (row(dlg, p) for p in (P_RFP, P_RFP2, P_VOL2))
check("a file already here says so and cannot be added twice", dlg.rows[r0]["what"].currentText().startswith("Already Here: Heron RFP")
      and not dlg.rows[r0]["what"].isEnabled() and dlg.ok.text() == "Add 2 Documents", (dlg.rows[r0]["what"].currentText(), dlg.ok.text()))
check("a version keeps its document's type and starts beside its document", dlg.rows[r1]["what"].currentText().startswith("Version of Heron RFP")
      and dlg.rows[r1]["typ"].currentText() == "Customer Doc" and not dlg.rows[r1]["typ"].isEnabled() and dlg.place_of(r1) == CUST + "/Amendment 0001"
      and dlg.rows[r1]["fol"].isEnabled() and dlg.rows[r2]["typ"].currentText() == "Deliverable Draft" and dlg.place_of(r2) == "Drafts"
      and not dlg.rows[r2]["vol"].isVisibleTo(dlg), (dlg.rows[r1]["typ"].currentText(), dlg.place_of(r1), dlg.place_of(r2)))
dlg.rows[r2]["what"].setCurrentIndex(0); app.processEvents()
as_new = dlg.place_of(r2) == "Reference" and dlg.type_of(r2) == "reference" and dlg.rows[r2]["typ"].isEnabled()
dlg.rows[r2]["what"].setCurrentIndex(1); app.processEvents()
check("... as a new document the row has its own type and folder; a version again, its document's", as_new and dlg.place_of(r2) == "Drafts")
check("... a customer document's version is ready to compare with the one before", dlg.compare_with(r1) is not None and dlg.compare_with(r2) is None)
dlg.take_out(r1); app.processEvents()
check("Remove takes a file out: the row goes and the button counts one fewer", dlg.table.isRowHidden(r1) and dlg.ok.text() == "Add 1 Document"
      and dlg.result_plan()[r1]["choice"] == "skip")
dlg.close()
AD.AddDialog.exec = lambda self: (QDialog.accept(self), QDialog.Accepted)[1]
real_plan = DI.plan


def planned(lib, paths, *a, **k):
    p = real_plan(lib, paths, *a, **k)
    for e in p:
        if e["path"] == P_VOL2:
            d = next(x for x in lib.all if x["name"].lower().startswith("heron vol 1"))
            e["cands"] = [(d, 1.0, "its name")]; e["choice"], e["doc"] = "version", d["id"]
    return p


DI.plan = planned
pg.add([P_VOL2])
check("a new version added through the window", wait(lambda: not pg.running() and len(doc("Heron Vol 1")["versions"]) == 2), len(doc("Heron Vol 1")["versions"]))
DI.plan = real_plan
check("... its file is beside its document, and the document is still where it was, with its type and volume", where("Heron Vol 1") == "Drafts"
      and on_disk("Heron Vol 1") == "Drafts" and T.of(pg.lib, doc("Heron Vol 1")) == ["draft"] and doc("Heron Vol 1").get("volume") == "Volume I Technical"
      and len(pg.lib.all) == 5, (where("Heron Vol 1"), on_disk("Heron Vol 1")))

# ------------------------------------------------------------------ files dropped on a folder
P_DROP = pdf(os.path.join(IN, "Relay handbook.pdf"), ["Handbook", "Thermal cycling of relay hardware."])
seen.clear()
AD.AddDialog.exec = lambda self: (seen.update(put=self.first, type=self.first_type), QDialog.accept(self), QDialog.Accepted)[2]
DT.pick(pg, DT.ALL); app.processEvents()
it = DT.find(pg, "p:Reference")
md = QMimeData(); md.setUrls([QUrl.fromLocalFile(P_DROP)])
ev = QDropEvent(pg.tree.visualItemRect(it).center(), Qt.CopyAction, md, Qt.LeftButton, Qt.NoModifier)
enter = QDragEnterEvent(ev.position().toPoint(), Qt.CopyAction, md, Qt.LeftButton, Qt.NoModifier)
QApplication.sendEvent(pg.tree.viewport(), enter); QApplication.sendEvent(pg.tree.viewport(), ev)
check("the folders take files dragged in from outside", enter.isAccepted())
check("files dropped on a folder open Add documents with Put in set to that folder", wait(lambda: "put" in seen) and seen["put"] == "Reference"
      and seen["type"] == "reference", seen)
check("... and the file goes there", wait(lambda: not pg.running() and doc("Relay handbook") is not None) and where("Relay handbook") == "Reference"
      and T.of(pg.lib, doc("Relay handbook")) == ["reference"], doc("Relay handbook") and where("Relay handbook"))
src = open(os.path.join(os.path.dirname(HERE), "skqt", "doctree.py"), encoding="utf-8").read()
check("the tree takes files from outside (it took only rows of the list before)", "hasUrls()" in src and "files_on(page, it" in src)
check("with All folders open and nothing asked, Put in starts where most of the files belong", AD.open_place(pg) is None
      and window([pdf(os.path.join(IN, "Heron Section M.pdf"), ["M.1 EVALUATION", "The Government will evaluate the technical volume."])])[0].first in (CUST, "", "Library/Our Documents"))
src = open(os.path.join(os.path.dirname(HERE), "skqt", "adddocs.py"), encoding="utf-8").read()
check("rules only: no network in the window's code", not any(x in src for x in ("import socket", "urllib", "requests", "http.client")))
w.close()
n = sum(checks)
print(f"\n{n}/{len(checks)} checks passed")
sys.exit(0 if n == len(checks) else 1)
