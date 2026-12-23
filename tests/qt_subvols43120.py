"""4.312.0 offscreen (UF-1, G2): Submission Check offers the newest draft of each volume that Documents has, and offers
the newer draft when the one in the check was an earlier version. One click; a volume he added from elsewhere is left
alone. Fictional (Kestrel)."""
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
import docversions as DV, docx, effort as E, subvols as SV, workspace as W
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


def word(name, *paras):
    p = os.path.join(tmp, name); d = docx.Document()
    for x in paras:
        d.add_paragraph(x)
    d.save(p)
    return p


def add(path, **kw):
    lib = DV.Library(ws.p("documents")).load()
    d, v = lib.add(path, DV.snapshot(os.path.basename(path), A.typed_chunks(path)), **kw)
    d["category"], d["draft"] = "ours", True
    if "II" in os.path.basename(path):
        d["volume"] = "Volume II: Management"
    lib.save()
    return d


app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.work_on("Kestrel"); w.go("finalcheck"); app.processEvents()
fp = w.finalcheck_page
check("no drafts: the page asks for volumes, as before", fp.none.isVisible() and not fp.ready.isVisible() and not fp.offer.isVisible())

v1 = word("A2614 Vol I Technical - Red team.docx", "Our approach to the Kestrel ground station.")
v2 = word("A2614 Vol II Management.docx", "How the work is managed.")
d1 = add(v1, doc_name="Technical volume"); add(v2, doc_name="Management volume")
fp.refresh(); app.processEvents()
check("drafts on Documents: the page offers them", fp.ready.isVisible() and not fp.none.isVisible(), (fp.ready.isVisible(), fp.none.isVisible()))
said = fp.ready.line.text()
check("... by name", "A2614 Vol I Technical - Red team.docx" in said and "A2614 Vol II Management.docx" in said, said)
fp.check_newest(run=False); app.processEvents()
check("one click puts both in the check", [os.path.basename(x["docx"]) for x in fp.volumes()] == [os.path.basename(v1), os.path.basename(v2)]
      and not fp.ready.isVisible() and not fp.offer.isVisible(), fp.volumes())

fp.set_exclude(["cover"], docx=fp.volumes()[0]["docx"])
v1b = word("A2614 Vol I Technical - Gold team.docx", "Our approach to the Kestrel ground station, revised.")
time.sleep(0.01)
add(v1b, doc_id=d1["id"])
fp.refresh(); app.processEvents()
t = fp.offer.say.text()
check("a newer draft of a volume in the check is offered, by name", fp.offer.isVisible() and "Gold team" in t and "Red team" in t, t)
fp.offer.button.click(); app.processEvents()
names = [os.path.basename(x["docx"]) for x in fp.volumes()]
check("... one click puts it in the older one's place", names == [os.path.basename(v1b), os.path.basename(v2)] and not fp.offer.isVisible(), names)
check("... and the pages that do not count go with it", fp.volumes()[0]["exclude"] == ["cover"], fp.volumes()[0])

other = word("Vol III Past Performance.docx", "From elsewhere.")
fp.add_volumes([other]); app.processEvents()
v3 = word("Vol III from Documents.docx", "Another file for the same volume."); add(v3, doc_name="PP")
fp.refresh(); app.processEvents()
check("a volume he added from elsewhere is left alone", not fp.offer.isVisible(), fp.offer.say.text())
import deliverables as DL, effortrec as RR
rec = RR.Record(ws.root)
v4 = word("Vol IV Price - Red team.docx", "Price."); d4 = add(v4, doc_name="Price volume")
DL.add(rec, "Volume IV Price", kind="Volume", owner="Dana", file=v4)
v4b = word("Vol IV Price - Gold team.docx", "Price, revised."); add(v4b, doc_id=d4["id"])
fp.refresh(); app.processEvents()
check("a volume that came from Deliverables is offered its newer draft too", fp.offer.isVisible() and "Vol IV Price - Gold team.docx" in fp.offer.say.text(), fp.offer.say.text())
fp.offer.button.click(); app.processEvents()
check("... and the deliverable's file is the newer one, once in the check", RR.Record(ws.root).data["deliverables"][0]["file"] == v4b
      and [os.path.basename(x["docx"]) for x in fp.volumes()].count(os.path.basename(v4b)) == 1 and not fp.offer.isVisible(), fp.volumes())
check("no effort: nothing is offered", SV.offers(None, None, []) == [])

print(f"QT SUBVOLS 43120 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
