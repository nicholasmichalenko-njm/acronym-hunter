"""4.174.0 (step DH5 of the Documents hub; Nicholas 2026-12-10, card D2: "Offered, one click to file it"), offscreen, on
the fictional Kestrel effort with a two-volume outline: the drafts are read from Documents only. A volume folder's newest
Word file is not read; it is offered on Documents, Drafts > Status and Acronyms > First use, and File as the next draft
keeps a copy as the newest version of that volume's draft (Draft 1 when the volume has none). The draft keeps its
volume's name through every version. A folder inside Drafts names the volume. A term's Used in volumes comes from the
drafts read, and the Volumes... command is gone. Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, setupdoc as SD, effortrec as RR, setupread as SR, docxw, draftvols as DV, draftoffer as DO, docversions as DVS, docfolders as F, typemarks as T
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow, TABS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk\n"
                                                 "Volume II Management\n2.1 Management Plan")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()



w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page)
M = w.review.M
vols = DV.volumes(M)
check("two volumes from the outline", len(vols) == 2, vols)


def draft(path, vol, secs, words, extra=""):
    doc = docxw.Doc()
    doc.heading(vol, 1)
    for lab in secs:
        doc.heading(lab, 2)
        doc.rich([(" ".join(["kestrel"] * words) + extra, None)])
    doc.save(path)
    return path


def lib():
    return DV._library(w.ws)


F1, F2 = os.path.join(tmp, "lib1"), os.path.join(tmp, "lib2"); os.makedirs(F1); os.makedirs(F2)
v1 = draft(os.path.join(F1, "Tech v1.docx"), vols[0], ["1.1 Technical Approach", "1.2 Risk"], 10)
w.go("drafts"); app.processEvents()
pg = w.drafts_page

# ---- a volume's folder is not read: its file is offered
check("before any folder: each volume has no draft, and nothing is offered",
      [r["file"] for r in DV.drafts(w.ws, M)] == [None, None] and DO.offers(w.ws, M) == [] and not pg.offer.isVisible())
pg.edit_folders({vols[0]: F1, vols[1]: F2}); app.processEvents()
rows = DV.drafts(w.ws, M)
check("a folder with a Word file: the volume still has no draft (the folder is not read)",
      [r["volume"] for r in rows] == vols and rows[0]["file"] is None, rows)
offs = DO.offers(w.ws, M)
check("... its newest Word file is offered, as Draft 1", len(offs) == 1 and offs[0]["volume"] == vols[0] and offs[0]["path"] == v1
      and offs[0]["doc"] == "", offs)
check("Drafts > Status shows the offer with one button, File as the next draft", pg.offer.isVisible()
      and pg.offer.button.text() == "File as the next draft" and "Tech v1.docx" in pg.offer.say.text()
      and "Draft 1" in pg.offer.say.text(), pg.offer.say.text())
check("... the volume's row says how to get its draft", "File as the next draft" in pg.v_table.item(0, 1).text(), pg.v_table.item(0, 1).text())
got = pg.read_all()
check("Read the drafts reads nothing from the folder", all(r["rep"] is None for r in got) and "No drafts on Documents yet" in pg.sum.text(), pg.sum.text())

# ---- File as the next draft
n = pg.offer.file(); app.processEvents()
L1 = lib()
d1 = DO.draft_named(L1, vols[0])
check("File as the next draft: one document on Documents, typed Draft, with the volume saved", n == 1 and d1 is not None
      and d1.get("draft") and d1.get("volume") == vols[0] and len(d1["versions"]) == 1 and "draft" in T.of(L1, d1), d1)
p1 = L1.path_of(L1.latest(d1))
check("... a copy is kept: the file in the volume's folder is still there, the draft's file is another",
      os.path.isfile(v1) and os.path.isfile(p1) and os.path.normcase(p1) != os.path.normcase(v1), p1)
check("... the offer is gone", DO.offers(w.ws, M) == [] and not pg.offer.isVisible())
rows = DV.drafts(w.ws, M)
check("the drafts are read from Documents: the volume's row is the document's file", rows[0]["volume"] == vols[0]
      and rows[0]["file"] == p1 and rows[0].get("doc") == d1["id"] and rows[1]["file"] is None, rows)
got = pg.read_all(); app.processEvents()
check("Read the drafts reads the draft on Documents", got[0]["rep"] is not None and got[0]["rep"]["matched"]
      and pg.v_table.item(0, 1).text() == os.path.basename(p1), [(r["file"], r["said"]) for r in got])
check("the drift report and Check a Draft see the draft on Documents", p1 in pg.drafts())

# ---- the next draft: a changed file in the folder
v2 = draft(os.path.join(F1, "Tech v2.docx"), vols[0], ["1.1 Technical Approach", "1.2 Risk"], 200)
offs = DO.offers(w.ws, M)
check("a newer file in the volume's folder is offered as the next draft of that document", len(offs) == 1
      and offs[0]["path"] == v2 and offs[0]["doc"] == d1["id"], offs)
pg.refresh(); app.processEvents()
check("... the line says it becomes the next draft", pg.offer.isVisible() and "next draft" in pg.offer.say.text(), pg.offer.say.text())
w.go("library"); app.processEvents()
lp = w.library_page
check("Documents shows the same offer above the list", getattr(lp, "offer", None) is not None and lp.offer.isVisible()
      and lp.offer.button.text() == "File as the next draft")
n = lp.offer.file(); app.processEvents()
L2 = lib(); d1 = L2.doc(d1["id"])
check("filed from Documents: the same document has two versions, the newest the new file", n == 1 and len(d1["versions"]) == 2
      and os.path.basename(L2.path_of(L2.latest(d1))) == "Tech v2.docx" and len([d for d in L2.all if d.get("draft")]) == 1,
      [v.get("file") for v in d1["versions"]])
check("... the draft keeps its name, so its checks are compared with the draft before", [r["volume"] for r in DV.drafts(w.ws, M)] == vols
      and os.path.basename(DV.drafts(w.ws, M)[0]["file"]) == "Tech v2.docx")
check("the same file is not offered twice", DO.offers(w.ws, M) == [] and not lp.offer.isVisible())

# ---- the folder under Drafts
have = F.places(L2)
if "Drafts" in have:
    check("with a Drafts folder, the filed draft is in the volume's own folder inside it",
          F.place_of(L2, d1) == "Drafts/" + F.clean(vols[0]), F.place_of(L2, d1))
    check("a folder inside Drafts names the volume", T.volume_of_place(L2, "Drafts/" + F.clean(vols[1])) == F.clean(vols[1])
          and T.volume_of_place(L2, "Drafts") == "" and T.volume_of_place(L2, "Reference/Old") == "")
else:
    check("an effort with no Drafts folder: the draft stays where Documents put it", F.place_of(L2, d1) is not None)

# ---- two volumes at once, and a draft added on Documents by hand
m1 = draft(os.path.join(F2, "Mgmt.docx"), vols[1], ["2.1 Management Plan"], 30)
v3 = draft(os.path.join(F1, "Tech v3.docx"), vols[0], ["1.1 Technical Approach", "1.2 Risk"], 220, " final")
os.utime(v3, (time.time() + 5, time.time() + 5))
w.go("draftacr"); app.processEvents()
fp = w.draftacr_page
check("First use shows the offer for both volumes with one button", fp.offer.isVisible()
      and fp.offer.button.text() == "File all 2 as the next drafts", fp.offer.button.text())
n = fp.offer.file(); app.processEvents()
rows = DV.drafts(w.ws, M)
check("both filed: each volume's row is its newest draft on Documents", n == 2
      and [os.path.basename(r["file"] or "") for r in rows] == ["Tech v3.docx", "Mgmt.docx"]
      and [r["volume"] for r in fp.rows] == vols and all(r["file"] for r in fp.rows), rows)
L3 = lib()
check("... one document per volume, three drafts of the first", len([d for d in L3.all if d.get("draft")]) == 2
      and len(L3.doc(d1["id"])["versions"]) == 3)

# ---- a term's volumes come from the drafts read
class _L:
    rows = {"KXT": {"Used in volumes": "Old Volume; " + vols[0]}, "SOW": {"Used in volumes": ""}, "ZZZ": {}}
import acrfound as AF
w.ws.set(AF.TEXT_KEY, {"SOW": {vols[0]: 2, vols[1]: 1}})
w.ws.set(AF.FIG_KEY, {"ZZZ": {vols[1]: ["Figure 1"]}})
ch = DO.sync_volumes(_L, w.ws, vols)
check("Used in volumes is filled from the drafts that use the term; a volume not read is kept", ch == 3
      and _L.rows["KXT"]["Used in volumes"] == "Old Volume" and _L.rows["SOW"]["Used in volumes"] == "; ".join(vols)
      and _L.rows["ZZZ"]["Used in volumes"] == vols[1], _L.rows)
w.go("acrlist"); app.processEvents()
from PySide6.QtWidgets import QAbstractButton
texts = [b.text() for b in w.findChildren(QAbstractButton)]
check("the Volumes... command is gone from the list", "Volumes..." not in texts)
src_bar = open(os.path.join(os.path.dirname(HERE), "skqt", "acrlistbar.py"), encoding="utf-8").read()
check("... and from Export the list...", 'D.button("Volumes..."' not in src_bar)

w.close()
n = sum(checks)
print(f"QT DRAFTS FROM DOCUMENTS 41740 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
