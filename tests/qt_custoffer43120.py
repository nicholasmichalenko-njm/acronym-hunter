"""4.312.0 offscreen (UF-1, G4): Acronyms offers the customer's glossary it sees on Documents; one click uses it, a newer
version takes the older one's place, "Not a list" is remembered, and nothing is added by itself. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
import app_gui as A
import custlistoffer as CO, docversions as DV, docx, effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
TERMS = [("KSE", "Kestrel Space Element"), ("GSE", "Ground Support Equipment"), ("TT&C", "Telemetry, Tracking and Command"), ("MOC", "Mission Operations Center"),
         ("CDR", "Critical Design Review"), ("PDR", "Preliminary Design Review")]


def word(name, rows, head=("Acronym", "Meaning"), text="The terms used in this solicitation."):
    p = os.path.join(tmp, name); d = docx.Document(); d.add_paragraph(text)
    t = d.add_table(rows=1, cols=2)
    for c, x in zip(t.rows[0].cells, head):
        c.text = x
    for r in rows:
        for c, x in zip(t.add_row().cells, r):
            c.text = x
    d.save(p)
    return p


def add(path, category="customer", **kw):
    lib = DV.Library(ws.p("documents")).load()
    d, _v = lib.add(path, DV.snapshot(os.path.basename(path), A.typed_chunks(path)), **kw)
    d["category"] = category
    lib.save()
    return d


add(word("Schedule.docx", [("Phase in", "Thirty days"), ("Base year", "One year")], ("Phase", "Length")), doc_name="Schedule")
add(word("Our terms list of acronyms.docx", TERMS), category="ours", doc_name="Our acronyms")
check("a table that is not a list, and our own list, are not offered", CO.offers(ws) == [], CO.offers(ws))
add(word("Kestrel Volume I.docx", TERMS), role="not_needed", doc_name="Kestrel Volume I")
check("nor is a file with no type and a table of terms, which may be our own draft (E36)", CO.offers(ws) == [], CO.offers(ws))
g = add(word("Attachment J-4.docx", TERMS), doc_name="Attachment J-4")
check("a customer's table of terms is seen by what is in it", [o["name"] for o in CO.offers(ws)] == ["Attachment J-4"], CO.offers(ws))

app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.work_on("Kestrel"); w.go("acronyms"); app.processEvents()
line = getattr(w, "custlist_offer", None)
check("Acronyms offers it, and nothing was added", line is not None and line.isVisible() and "Attachment J-4" in line.say.text() and not ws.get("client_lists", []), line)
line.button.click(); app.processEvents()
lists = W.Workspace(ws.root, "Kestrel").get("client_lists", [])
check("one click: the list is in use", len(lists) == 1 and len(lists[0]["rows"]) == 6 and "1 of 1" in w.acr_topline.cust.text() and not line.isVisible(), (lists, w.acr_topline.cust.text()))
w.go("library"); app.processEvents()
check("the line is gone from other pages", not line.isVisible())

add(word("Attachment J-4 Amendment 1.docx", TERMS + [("CONOPS", "Concept of Operations")]), doc_id=g["id"])
w.go("acronyms"); app.processEvents()
check("a newer version is offered", line.isVisible() and "newer version" in line.say.text(), line.say.text())
line.button.click(); app.processEvents()
lists = W.Workspace(ws.root, "Kestrel").get("client_lists", [])
check("... and takes the older one's place", len(lists) == 1 and len(lists[0]["rows"]) == 7 and not line.isVisible(), lists)

add(word("Glossary of schedule words.docx", [("Base year", "One year")], ("Phase", "Length")), doc_name="Glossary of schedule words")
w.go("library"); w.go("acronyms"); app.processEvents()
check("a document named a glossary is offered", line.isVisible() and "Glossary of schedule words" in line.say.text(), line.say.text())
line.no.click(); app.processEvents()
w.go("library"); w.go("acronyms"); app.processEvents()
check("Not a list: it is not offered again", not line.isVisible() and CO.offers(W.Workspace(ws.root, "Kestrel")) == [], line.say.text())

print(f"QT CUSTOFFER 43120 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
