"""4.337.0 offscreen (step AD-1 of claude/stationkeeper-documents-hub-direction.md; Nicholas's cards and words of
2026-12-23: "A. Each file shows its own", "One type, with its stage beside it", "it should automatically make it go to a
Program Documents folder"). The Add Documents card, for an effort and for a program: each row shows its own Type and
Folder; Set All Files To shows with two or more files and fills every row; a Customer Doc has its stage and number
beside it; a program is never asked a folder. Fictional (Heron, Osprey)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import deliverables as DL, docfolders as F, docintake as DI, docxw, effortfolders as EF, effortrec as RR, owntypes as OT, pdfmini, programs as PG, typemarks as T
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import adddocs as AD
from skqt import design as D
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


def words(box):
    return [box.itemText(i) for i in range(box.count())]


def said(dlg):
    return " ".join(x.text() for x in dlg.findChildren(QLabel) if x.isVisibleTo(dlg))


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
w.go("library"); app.processEvents()
pg = w.library_page; pg.refresh(); app.processEvents()
CUST = F.rel(pg.lib, EF.folder(LIST, "customer", make=False))
VOL = F.rel(pg.lib, EF.folder(LIST, "volumes", make=False))
rec = RR.Record(w.ws.root)
x = DL.add(rec, "Pricing Form", kind="Form"); DL.get(rec, x)["shred_kind"] = "form"; rec.save()
IN = os.path.join(tmp, "in")
P_RFP = pdf(IN + "/Heron RFP.pdf", ["L.1 GENERAL", "The offeror shall submit two volumes.", "Each volume is bound separately."])
P_VOL = docx(IN + "/Heron Vol 1 Technical.docx", ["1.0 Approach", "Our relay crew operates the northern stations."])
P_FORM = pdf(IN + "/Heron Pricing Form.pdf", ["Pricing form", "Enter the price for each line item."])
SIX = ["Customer Doc", "Deliverable Draft", "Redline", "Form to Fill In", "File to Submit", "Reference"]


def window(paths, put=None):
    pg._put_in = put
    return AD.window(pg, DI.plan(pg.lib, list(paths), DI.read))


# ------------------------------------------------------------------ an effort's card
dlg = window([P_RFP, P_VOL, P_FORM], CUST); dlg.show(); app.processEvents()
W = dlg.rows
heads = [dlg.table.horizontalHeaderItem(c).text() for c in range(dlg.table.columnCount())]
check("the card is Add Documents to Heron: File, Type, Folder and Details", dlg.windowTitle() == "Add Documents to Heron"
      and heads == ["File", "Type", "Folder", "Details", ""], (dlg.windowTitle(), heads))
check("each row shows its real type and folder", all(r["typ"].currentText() == "Customer Doc" and r["fol"].currentText() == CUST
      and r["typ"].isVisibleTo(dlg) and r["fol"].isVisibleTo(dlg) for r in W), [(r["typ"].currentText(), r["fol"].currentText()) for r in W])
check("the types are the six, after No Type", words(W[0]["typ"]) == ["No Type"] + SIX, words(W[0]["typ"]))
check("nothing says Same as the top line, and nothing warns that no tool reads a file",
      not any("top line" in x.lower() for r in W for x in words(r["typ"]) + words(r["fol"])) and "tool" not in said(dlg).lower(), said(dlg))
W[1]["typ"].pick("draft"); W[2]["typ"].pick("fill"); app.processEvents()
check("a Deliverable Draft goes to the volumes' folder, on its own row alone", dlg.place_of(1) == VOL and dlg.place_of(0) == CUST, (dlg.place_of(1), VOL))
check("Details asks only what the type needs: a stage for a Customer Doc", W[0]["stage"].isVisibleTo(dlg) and not W[0]["vol"].isVisibleTo(dlg)
      and not W[0]["deliv"].isVisibleTo(dlg) and [x for x in words(W[0]["stage"]) if x] == ["No Stage", "Draft", "Final", "Amendment"], words(W[0]["stage"]))
check("... Draft Of for a Deliverable Draft", W[1]["vol"].isVisibleTo(dlg) and not W[1]["stage"].isVisibleTo(dlg)
      and words(W[1]["vol"])[0] == "The Whole Response", words(W[1]["vol"]))
check("... the deliverable for a Form to Fill In", W[2]["deliv"].isVisibleTo(dlg) and W[2]["deliv"].currentText().startswith("Pricing Form")
      and not W[2]["stage"].isVisibleTo(dlg), W[2]["deliv"].currentText())
check("the button counts them", dlg.ok.text() == "Add 3 Documents")
W[0]["stage"].setCurrentIndex(W[0]["stage"].findText("Final")); app.processEvents()
check("a final has no number; an amendment and a draft have one", not W[0]["num"].isVisibleTo(dlg))

# Set All Files To
check("Set All Files To shows with two or more files", dlg.all_row.isVisibleTo(dlg) and "Set All Files To" in said(dlg))
dlg.all_fol.pick(CUST); app.processEvents()
check("... its Folder fills every row's", [dlg.place_of(r) for r in range(3)] == [CUST] * 3 and [dlg.type_of(r) for r in range(3)] == ["customer", "draft", "fill"],
      [(dlg.place_of(r), dlg.type_of(r)) for r in range(3)])
dlg.all_typ.pick("reference"); app.processEvents()
check("... its Type fills every row's, and the line is ready for the next one", [r["typ"].currentText() for r in W] == ["Reference"] * 3
      and dlg.all_typ.currentIndex() == -1)
W[0]["typ"].pick("customer"); W[1]["typ"].pick("draft"); W[2]["typ"].pick("fill"); app.processEvents()
check("a folder a person set stays when the type changes", dlg.place_of(1) == CUST)
W[1]["fol"].pick(VOL); app.processEvents()
dlg.take_out(2); app.processEvents()
check("Remove takes one file out", dlg.ok.text() == "Add 2 Documents" and dlg.table.isRowHidden(2))
one = window([P_RFP], CUST); one.show(); app.processEvents()
check("with one file there is no Set All Files To", not one.all_row.isVisibleTo(one) and one.ok.text() == "Add 1 Document")

# an own label, typed
one.rows[0]["typ"].type_in("Teaming Agreement"); app.processEvents()
check("a name typed in the Type list is an own label", one.type_of(0) == "own:Teaming Agreement" and not one.rows[0]["stage"].isVisibleTo(one))
one.rows[0]["typ"].type_in("reference"); app.processEvents()
check("... and a type's own name is that type", one.type_of(0) == "reference" and one.rows[0]["typ"].currentText() == "Reference")
one.rows[0]["typ"].pick(""); app.processEvents()
check("no type is allowed and says nothing", one.ok.isEnabled() and one.problems() == [] and not one.rows[0]["says"].isVisibleTo(one))
one.close(); dlg.close()

# ------------------------------------------------------------------ added
FILL = {}
AD.AddDialog.exec = lambda self: (FILL["do"](self), self.accept(), QDialog.Accepted if self.result() == QDialog.Accepted else QDialog.Rejected)[2]


def doc(name):
    return next((d for d in pg.lib.all if d["name"].lower().startswith(name.lower())), None)


def first(dlg):
    r = {os.path.basename(e["path"]): i for i, e in enumerate(dlg.plan)}
    a, b, c = r["Heron RFP.pdf"], r["Heron Vol 1 Technical.docx"], r["Heron Pricing Form.pdf"]
    dlg.rows[a]["typ"].pick("customer"); dlg.rows[a]["stage"].setCurrentIndex(dlg.rows[a]["stage"].findText("Final"))
    dlg.rows[b]["typ"].pick("draft"); dlg.rows[c]["typ"].type_in("Pricing Aid")


FILL["do"] = first
pg.add([P_RFP, P_VOL, P_FORM])
ok = wait(lambda: not pg.running() and doc("Heron Pricing") is not None)
d = doc("Heron RFP")
check("added: the Customer Doc has its stage, and the app filled its short name and kind", ok and T.of(pg.lib, d) == ["customer"]
      and d["versions"][0].get("arrived_as") == "Final RFP" and d["versions"][0]["part_of"] == "Solicitation" and d.get("initial") and d.get("type"), d)
check("... the draft is a draft, the other has the own label, and the label is offered from now on", T.names(pg.lib, doc("Heron Vol 1")) == ["Deliverable Draft"]
      and T.names(pg.lib, doc("Heron Pricing")) == ["Pricing Aid"] and "Pricing Aid" in [n for _k, n in T.offered(pg.lib)] and OT.names("effort") == ["Pricing Aid"])

# an amendment arrives: a new version of the same document
P_AMD = pdf(IN + "/Heron Amendment 0001.pdf", ["L.1 GENERAL", "The offeror shall submit three volumes."])
FILL.pop("do")
dlg = window([P_AMD]); dlg.show(); app.processEvents()
W = dlg.rows
W[0]["typ"].pick("customer"); app.processEvents()
check("an amendment's row: Customer Doc, Amendment, its number", W[0]["stage"].currentText() == "Amendment" and W[0]["num"].value() == 1
      and W[0]["num"].text() == "0001" and W[0]["num"].isVisibleTo(dlg), (W[0]["stage"].currentText(), W[0]["num"].text()))
check("... and what it is a version of", W[0]["what"].isVisibleTo(dlg) and words(W[0]["what"])[0].startswith("New Document")
      and "Version of Heron RFP" in words(W[0]["what"]), words(W[0]["what"]))
dlg.close()


def amend(dlg):
    dlg.rows[0]["typ"].pick("customer")
    b = dlg.rows[0]["what"]; b.setCurrentIndex(b.findText("Version of Heron RFP"))
    FILL["said"] = (dlg.rows[0]["typ"].currentText(), dlg.rows[0]["typ"].isEnabled(), dlg.rows[0]["stage"].isVisibleTo(dlg), dlg.place_of(0))


FILL["do"] = amend
pg.add([P_AMD])
ok = wait(lambda: not pg.running() and len(doc("Heron RFP")["versions"]) == 2)
d = doc("Heron RFP")
check("a version keeps its document's type and folder, and has its own stage", ok and FILL["said"] == ("Customer Doc", False, True, CUST), FILL.get("said"))
check("... it is Amendment 0001 of the same document", d["versions"][1]["arrived_as"] == "Amendment 0001" and d["versions"][1]["label"] == "Amendment 0001"
      and len(pg.lib.all) == 3, d["versions"][1])
check("... and ready to compare with the one before", pg._plan[0].get("compare") is True)
check("the list has no Used By column", [pg.table.horizontalHeaderItem(c).text() for c in range(pg.table.columnCount())]
      == ["Document", "Kind", "Source", "Version", "Type", "Status"])
check("nothing on the page says a tool reads or does not read a type", not any("tool" in (pg.table.item(r, 4).toolTip() + pg.table.horizontalHeaderItem(4).toolTip()).lower()
      for r in range(pg.table.rowCount()) if pg.table.item(r, 4)))

# ------------------------------------------------------------------ a program's card
PG.create(w.efforts, os.environ["SK_DATA_DIR"], "Osprey"); w.open_effort("Osprey"); app.processEvents()
w.go("library"); app.processEvents(); pg.refresh(); app.processEvents()
root = F.root(pg.lib)
folders = lambda: sorted(F.rel(pg.lib, os.path.join(a, b)) for a, bs, _f in os.walk(root) for b in bs if "app data" not in os.path.join(a, b))   # noqa: E731
was = folders()
G = [docx(IN + "/Osprey ECN Report.docx", ["Engineering change report"]), pdf(IN + "/Osprey Data.pdf", ["Data for the relay"])]
FILL.pop("do", None)
dlg = window(G); dlg.show(); app.processEvents()
check("a program's card is Add Program Documents to Osprey and never asks a folder", dlg.windowTitle() == "Add Program Documents to Osprey"
      and dlg.table.isColumnHidden(AD.C_FOLDER) and not dlg.all_fol.isVisibleTo(dlg) and not any(r["fol"].isVisibleTo(dlg) for r in dlg.rows))
check("... it says where they go", "Saved in Program Documents." in said(dlg), said(dlg))
check("... its types are the program's", words(dlg.rows[0]["typ"]) == ["No Type", "ECN Report", "Engineering Report", "Test Document", "Specification", "Briefing", "Reference"],
      words(dlg.rows[0]["typ"]))
check("... with nothing of an effort's beside them", dlg.table.isColumnHidden(AD.C_ASK))
check("... wherever the files were dropped", window(G, "").place_of(0) == PG.DOCS)
dlg.close()


def prog(dlg):
    dlg.rows[0]["typ"].pick("own:ECN Report"); dlg.rows[1]["typ"].type_in("Data Workbook")


FILL["do"] = prog
pg.add(G)
ok = wait(lambda: not pg.running() and doc("Osprey Data") is not None)
check("a program's files land in Program Documents, on disk too", ok and all(F.place_of(pg.lib, d) == PG.DOCS
      and os.path.isfile(os.path.join(root, PG.DOCS, d["versions"][0]["file"])) for d in pg.lib.all) and len(pg.lib.all) == 2,
      [(d["name"], F.place_of(pg.lib, d)) for d in pg.lib.all])
check("... with their types, and no folder made beside it", T.names(pg.lib, doc("Osprey ECN")) == ["ECN Report"]
      and T.names(pg.lib, doc("Osprey Data")) == ["Data Workbook"] and folders() == was, (folders(), was))
check("a label typed in a program is offered in programs only", "Data Workbook" in OT.names("program") and "Data Workbook" not in OT.names("effort"))
check("the page says program, not effort", "Open the Program's Folder" in pg.foot.text() and "effort" not in pg.foot.text().lower()
      and pg.folder_lbl.text().startswith("Program folder:") and "effort" not in pg.foot.toolTip().lower(), (pg.foot.text(), pg.folder_lbl.text()))
shows = [pg.type_f.itemText(i) for i in range(pg.type_f.count())]
check("Show lists the program's types, and no Customer Doc", "ECN Report" in shows and "Customer Doc" not in shows, shows)
w.open_effort("Heron"); app.processEvents(); w.go("library"); app.processEvents(); pg.refresh(); app.processEvents()
shows = [pg.type_f.itemText(i) for i in range(pg.type_f.count())]
check("... and an effort's again in an effort", "Customer Doc" in shows and "ECN Report" not in shows and "Open the Effort's Folder" in pg.foot.text(), shows)
w.close()
print(f"\n{sum(checks)}/{len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
