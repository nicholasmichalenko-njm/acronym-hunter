"""4.312.0 (UF-1, G7), offscreen: Copy Review's edited copy is offered as the draft's next version; until it is added no
tool takes it for a draft; once added, Documents, Acronyms and Copy Review hold the same newest draft. Fictional
(Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docversions as DV, docxw, draftoffer as DO, editednext as EN, effort as E, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
vols = os.path.join(ED, "Volumes"); os.makedirs(vols)
draft = os.path.join(vols, "Volume II.docx")
d = docxw.Doc(); d.heading("2.1 Operations", 2)
d.para("The the operations team staffs the ground station with 4 controllers."); d.save(draft)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.efforts.put("Kestrel", volumes_dir=vols)
w.open_effort("Kestrel"); app.processEvents()
lib = DV.Library(w.ws.p("documents")).load()
doc, _how = DO.file_draft(lib, draft)
w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
found = pg.add_files([draft], run=True)
pg.draft.setCurrentIndex(pg.draft.findData(draft)); app.processEvents()
check("nothing is offered before a copy is made", not pg.edited_offer.isVisible())
for f in pg.found:
    if f["rule"] == "doubled":
        pg.status[f["key"]] = "Accepted"
out = pg.make_copy(); app.processEvents()
check("the copy is beside the draft", out and os.path.dirname(out) == vols and EN.is_copy(out), out)
check("Copy Review offers it as the next draft of this one", pg.edited_offer.isVisible() and os.path.basename(out) in pg.edited_offer.say.text()
      and "next draft of Volume II" in pg.edited_offer.say.text() and pg.edited_offer.button.text().casefold() == "add as the next draft", pg.edited_offer.say.text())
check("until then no tool takes it for a draft", out not in [p for _n, p in w.home_page.theme_drafts()] and draft in [p for _n, p in w.home_page.theme_drafts()])
import draftvols as DVO
before = DVO.marked(w.ws)
pg.edited_offer.button.click(); app.processEvents()
lib = DV.Library(w.ws.p("documents")).load(); d = lib.doc(doc["id"])
check("one press: it is the draft's second version", len(d["versions"]) == 2 and d["draft"] and d["versions"][-1]["label"] == "Draft 2", [v.get("label") for v in d["versions"]])
check("... the newest draft every tool reads", DVO.marked(w.ws) != before and os.path.basename(DVO.marked(w.ws)[0]).startswith("Volume II - edited"), DVO.marked(w.ws))
check("... and the offer is gone", not pg.edited_offer.isVisible())
check("... the file beside the draft stays", os.path.isfile(out) and os.path.isfile(draft))
pg.refresh(); app.processEvents()
check("it is not offered again when the page opens", not pg.edited_offer.isVisible())
other = os.path.join(vols, "Volume II - edited notes.docx"); docxw.Doc().save(other)
check("a file only named like one is left alone", not EN.is_copy(other) and EN.copies(draft) == [out])

print(f"QT EDITED NEXT {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
__import__("hangguard").end(0 if all(checks) else 1)
