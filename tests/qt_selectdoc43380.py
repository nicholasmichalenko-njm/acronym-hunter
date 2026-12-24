"""4.338.0 offscreen (step AD-3 of claude/stationkeeper-documents-hub-direction.md, calls j to l; Nicholas's card of
2026-12-23 20:19 MT, "Pick it in the tool, no Send To"; his words 20:13 MT: "if I plan to use a tool on it, I will just
grab it from the select a doc menu"). One Select a Document list, read from Documents, in every tool: a draft in a
subfolder and a program's document are on it, the suggested first; no tool keeps the effort's file from before; the last
document he worked on is ready to pick in the next tool, and nothing runs. Fictional (Heron, Raven, Osprey)."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import docfolders as F, docintake as DI, docxw, pdfmini, programs as PG
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
hangguard.arm("QT SELECT DOC 43380", 300)
from skqt import adddocs as AD, design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info, flush=True)


IN = os.path.join(tmp, "in"); os.makedirs(IN)


def docx(name, lines):
    p = os.path.join(IN, name); d = docxw.Doc()
    for x in lines:
        d.para(x)
    d.save(p)
    return p


def picture(name, color="#336699"):
    p = os.path.join(IN, name); im = QImage(60, 40, QImage.Format_RGB32); im.fill(QColor(color)); im.save(p)
    return p


def with_picture(path, png):
    """A picture put inside a made Word file, as Word stores one."""
    out = path + ".x"
    with zipfile.ZipFile(path) as z, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as o:
        for n in z.namelist():
            b = z.read(n)
            if n == "word/document.xml":
                blip = ('<w:p><w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
                        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:blip r:embed="rIdPic" '
                        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/></a:graphic></wp:inline></w:drawing></w:r></w:p>')
                b = b.replace(b"<w:body>", b"<w:body>" + blip.encode())
            if n == "word/_rels/document.xml.rels":
                b = b.replace(b"</Relationships>", b'<Relationship Id="rIdPic" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                              b'relationships/image" Target="media/image9.png"/></Relationships>')
            o.writestr(n, b)
        o.write(png, "word/media/image9.png")
    os.replace(out, path)
    return path


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
import roleaccess as _RA
for _k in _RA.PREVIEW:                       # Fix a Copy is a Preview tool
    _RA.set_preview(cfg, _k, True)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=8):
    for _ in range(n):
        app.processEvents()


def effort(n):
    w.settings_page.new_effort({"name": n, "path": os.path.join(tmp, "Efforts", n, n + "_Effort_List.xlsx"), "first_use": "volume"}); pump()


def put(path, kind, place):
    pg = w.library_page; pg.refresh()
    plan = DI.plan(pg.lib, [path], DI.read); d = AD.AddDialog(pg, plan, pg.lib, pg.effort_rec(), place)
    if kind:
        d.rows[0]["typ"].pick(kind)
    p = d.result_plan(); made = DI.apply(pg.lib, p, pg._customer_dir()); pg._plan = p; pg.refresh(); AD.finish(pg, p, made); pg.refresh(); pump()
    return pg.lib.doc(made[0][0]["id"])


def name_at(combo):
    return os.path.basename(combo.currentData() or "")


def words(combo):
    return [combo.itemText(i) for i in range(combo.count()) if combo.itemText(i)]


effort("Heron"); w.open_effort("Heron"); pump(); w.go("library"); pump()
F.new_folder(w.library_page.lib, "01_Proposal", "Pink Team")
TOP = put(docx("Top Draft.docx", ["1.0 Approach", "We will utilize the relay in order to operate."]), "draft", "01_Proposal")
PINK = put(with_picture(docx("Pink Draft.docx", ["1.0 Approach", "Text of the pink draft."]), picture("inside.png")), "draft", "01_Proposal/Pink Team")
MEMO = put(docx("Loose Memo.docx", ["Memo", "Something else."]), None, "03_Briefings and Approvals")
SOW = put(pdfmini.write(os.path.join(IN, "Heron SOW.pdf"), [["C.1 SCOPE", "The contractor shall operate the relay."]], size=9) or os.path.join(IN, "Heron SOW.pdf"),
          "customer", "02_Customer Documents")
PIC = put(picture("Relay Map.png", "#884422"), None, "04_Graphics" if "04_Graphics" in F.places(w.library_page.lib) else "")

import docchoice as DC
from skqt import docpicker as DP

# ------------------------------------------------------------------ the list itself
rows = DC.rows(w.ws, "techedit")
check("the list: what the type suggests first, then the rest the tool can read; a draft in a subfolder is on it",
      [r.name for r in rows] == ["Pink", "Top", "Loose Memo"] and [r.suggested for r in rows] == [True, True, False], rows)
check("each line has the folder and the version", "Pink Team" in DC.words(rows[0]) and "Draft 1" in DC.words(rows[0]), [DC.words(r) for r in rows])
check("Shred's and Acronyms' lists hold the customer's document first", DC.rows(w.ws, "shred")[0].name == "Heron SOW" and "Heron SOW" in [r.name for r in DC.rows(w.ws, "acronyms") if r.suggested])

# ------------------------------------------------------------------ Copy Review, Readability
te, rd, au, fx = w.techedit_page, w.readability_page, w.audit_page, w.fixcopy_page
w.go("techedit"); pump()
got = words(te.draft)
check("Copy Review lists the same documents, and ends with Add a File From This PC...", [x.split("  (")[0] for x in got]
      == ["Pink", "Top", "Loose Memo", DP.ADD], got)
check("... its value is still the file's path", os.path.isfile(te.draft.currentData()) and name_at(te.draft) == "Pink Draft.docx", te.draft.currentData())
check("... the line that adds a file has no path", te.draft.itemData(te.draft.count() - 1) is None)
check("... and nothing ran", not te.found and te.cur is None)
w.go("readability"); pump()
check("Readability has the same list", words(rd.draft) == got, words(rd.draft))

# ------------------------------------------------------------------ the last document goes along
i = rd.draft.findText("Loose Memo", Qt.MatchStartsWith); rd.draft.setCurrentIndex(i); rd.draft.activated.emit(i); pump()
w.go("techedit"); pump()
check("picked in Readability, it is ready in Copy Review", name_at(te.draft) == "Loose Memo.docx", name_at(te.draft))
check("... and only picked: nothing was reviewed or read", not te.found and te.cur is None and not rd.stats)
w.go("fixcopy"); pump()
check("... ready in Fix Formatting", os.path.basename(fx.path or "") == "Loose Memo.docx", fx.path)
check("Fix Formatting lists the draft in the subfolder", "Pink Draft.docx" in [os.path.basename(p) for p in fx.draft_paths()], fx.draft_paths())
w.go("audit"); pump()
check("Check a Draft holds the drafts, the subfolder's too, and the one carried, picked", {"Pink Draft.docx", "Top Draft.docx", "Loose Memo.docx"}
      == {os.path.basename(p) for p in au.paths()} and [i.text() for i in au.files.selectedItems()] == ["Loose Memo.docx"], au.paths())
check("... with nothing checked", not au.results)
w.go("library"); pump(); pg = w.library_page; pg.select(TOP["id"]); pump()
w.go("readability"); pump()
check("a document picked on Documents goes along too", name_at(rd.draft) == "Top Draft.docx", name_at(rd.draft))
w.go("library"); pump(); pg.select(SOW["id"]); pump(); w.go("techedit"); pump()
check("a tool that cannot read it opens with nothing picked", te.draft.currentIndex() == -1 and te.draft.currentData() is None, name_at(te.draft))
te.refresh(); check("... and stays so when the page is filled again", te.draft.currentIndex() == -1)
i = te.draft.findText("Top", Qt.MatchStartsWith); te.draft.setCurrentIndex(i); te.draft.activated.emit(i)
te.run(); had = len(te.found)
w.go("readability"); i = rd.draft.findText("Pink", Qt.MatchStartsWith); rd.draft.setCurrentIndex(i); rd.draft.activated.emit(i)
w.go("techedit"); pump()
check("with findings open, Copy Review keeps its draft", had and name_at(te.draft) == "Top Draft.docx" and len(te.found) == had, (had, name_at(te.draft)))

# ------------------------------------------------------------------ the window for tools that keep a list of their own
from skqt import acrselect as SL, toolpick as TP
w.go("library"); pump(); pg.select(MEMO["id"]); pump(); w.go("assign"); pump()
dlg = DP.window(w.assign_page, "shred", DC.rows(w.ws, "shred"))
check("Shred's window: Select a Document, the suggested first, the one carried ticked", dlg.windowTitle() == "Select a Document"
      and [r.name for r in dlg.picked()] == ["Loose Memo"] and dlg.shown()[0].name == "Heron SOW", ([r.name for r in dlg.picked()], [r.name for r in dlg.shown()]))
check("... a file from this PC can be added from it", dlg.b_add.text() == DP.ADD)
dlg.find.setText("pink"); check("... Find narrows it", [r.name for r in dlg.shown()] == ["Pink"], [r.name for r in dlg.shown()])
w.go("acronyms"); pump()
SL.choose(w.acronym_page, run=False); sd = w.acronym_page._select_dialog
check("Acronyms' window is the same one, the document carried ticked and nothing read", isinstance(sd, DP.Window) and [r.name for r in sd.picked()] == ["Loose Memo"]
      and w.acronym_page.worker is None, sd.windowTitle())
check("Redlining's too", "Loose Memo" in [r.name for r in DC.rows(w.ws, "redline")])

# ------------------------------------------------------------------ Graphics Review
import draftfigs
got = draftfigs.pictures(PINK and w.library_page.lib.path_of(w.library_page.lib.doc(PINK["id"])["versions"][-1]))
check("the pictures inside a Word document are found, with no reading", len(got) == 1 and got[0]["ext"] == ".png" and got[0]["data"][:4] == b"\x89PNG", [(g["label"], g["ext"]) for g in got])
gr = w.pages["graphicsreview"]; w.go("graphicsreview"); pump()
from skqt import picsfromdocs as GD
rows = DC.rows(w.ws, "graphics")
check("Graphics Review lists the pictures on Documents, and the documents that can hold some", rows[0].name == "Relay Map" and "Pink" in [r.name for r in rows], [r.name for r in rows])
n0 = len(gr.win.st["pics"])
GD.take(gr.win, w, [next(r for r in rows if r.name == "Relay Map")]); pump()
check("a picture on Documents comes in", len(gr.win.st["pics"]) == n0 + 1 and "Relay Map" in gr.win.st["pics"][-1]["name"], [p["name"] for p in gr.win.st["pics"]])
GD.take(gr.win, w, [next(r for r in rows if r.name == "Pink")], inside=lambda found: found); pump()
check("... and the pictures inside a document, named by it", len(gr.win.st["pics"]) == n0 + 2 and "Pink" in gr.win.st["pics"][-1]["name"], [p["name"] for p in gr.win.st["pics"]])
check("... from the plus; the PC is still a way in", gr.win.picker is not None)

# ------------------------------------------------------------------ another effort, then a program: nothing from before
w.go("readability"); pump(); rd.read(); read_before = rd.t.rowCount()
effort("Raven"); w.open_effort("Raven"); pump(); w.go("library"); pump()
RAV = put(docx("Raven Draft.docx", ["1.0 Approach", "Raven text."]), "draft", "01_Proposal")
for step in ("techedit", "readability", "audit", "fixcopy"):
    w.go(step); pump()
lists = {"Copy Review": words(te.draft), "Readability": words(rd.draft), "Check a Draft": [os.path.basename(p) for p in au.paths()],
         "Fix Formatting": [os.path.basename(p) for p in fx.draft_paths()]}
check("another effort: no tool lists a file of the effort before", not any("Draft" in x and "Raven" not in x or "Memo" in x for v in lists.values() for x in v), lists)
check("... each lists this effort's draft, picked", name_at(te.draft) == name_at(rd.draft) == "Raven Draft.docx" and lists["Check a Draft"] == ["Raven Draft.docx"]
      and lists["Fix Formatting"] == ["Raven Draft.docx"], lists)
check("... and Readability no longer shows the figures of the draft before", read_before and not rd.stats and rd.t.rowCount() == 0, (read_before, rd.sum.text()))
check("... and the last document is forgotten", DP.carried(w) in ("", RAV["id"]), DP.carried(w))
PG.create(w.efforts, os.environ["SK_DATA_DIR"], "Osprey"); w.open_effort("Osprey"); pump(12); w.go("library"); pump()
ECN = put(docx("ECN Report.docx", ["Engineering change.", "The station is moved."]), None, "Program Documents")
for step in ("techedit", "readability", "audit", "fixcopy"):
    w.go(step); pump()
lists = {"Copy Review": words(te.draft)[:-1], "Readability": words(rd.draft)[:-1], "Check a Draft": au.paths(), "Fix Formatting": fx.draft_paths()}
check("a program: its document is in every tool, alone", all(len(v) == 1 and "ECN Report" in v[0] for v in lists.values()), lists)
check("... picked in Copy Review, no type needed", name_at(te.draft) == "ECN Report.docx", name_at(te.draft))
w.open_effort("Heron"); pump(12); w.go("techedit"); pump()
check("back in the first effort: its own again", "Pink" in " ".join(words(te.draft)) and "ECN" not in " ".join(words(te.draft)), words(te.draft))

# ------------------------------------------------------------------ a file from this PC goes to Documents first
asked = []
w.library_page.add = lambda paths=None, **k: asked.append(list(paths or [])) or True
DP.add_from_pc(te, "techedit", paths=[docx("New One.docx", ["New."])])
check("Add a File From This PC... hands it to Documents, and comes back when it is filed", len(asked) == 1 and asked[0][0].endswith("New One.docx")
      and callable(w.library_page.then), asked)
then = w.library_page.then; NEW1 = os.path.join(IN, "New One.docx"); OTHER = docx("Other.docx", ["Other."])
w.go("library"); w.library_page._plan = [{"path": OTHER, "sha": "0"}]; then([(TOP, {})]); pump()
check("... closed without adding, the next add of another file opens no tool", w.stack.currentWidget() is w.library_page and DP.carried(w) != TOP["id"])
import docversions as DV
top_file = w.library_page.lib.path_of(w.library_page.lib.doc(TOP["id"])["versions"][-1])
DP.add_from_pc(te, "techedit", paths=[top_file]); then = w.library_page.then
w.library_page._plan = [{"path": top_file, "sha": DV.sha256(top_file), "dup": True}]; then([]); pump()
check("... a file Documents already has opens the tool on it, with no second copy", w.stack.currentWidget() is te and name_at(te.draft) == "Top Draft.docx", name_at(te.draft))
w.library_page.add = lambda paths=None, **k: None
DP.add_from_pc(te, "techedit", paths=[OTHER]); check("... Documents busy: nothing waits", w.library_page.then is None)
w.go("techedit"); pump(); had = te.draft.currentData(); DP.add_from_pc = lambda *a, **k: None
i = te.draft.count() - 1; te.draft.setCurrentIndex(i); te.draft.activated.emit(i); pump()
check("... closed, the page keeps the draft it had", had and te.draft.currentData() == had, (had, te.draft.currentData()))
w.close()
print(f"QT SELECT DOC 43380 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
