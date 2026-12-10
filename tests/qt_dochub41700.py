"""4.170.0 offscreen (step DH1 of claude/stationkeeper-documents-hub-direction.md; Nicholas 2026-12-10, "Go"): the
Documents page's shape. Documents has no tabs (Customer Q&A and Data calls are Overview's; What changed opens from a
version's row). One row holds Add documents..., New folder, Move to..., Show and Find, with no More. The count, the
effort's folder and the Trash are one line under the list. A document's older versions sit under it behind an arrow,
indented and grey, newest first (a draft's are open, any other document's closed), each with Compare with the one after
it. A double-click, or Enter, opens the file. No stored data changes. Fictional (Osprey)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docintake as DI, docversions as DV, effort as E, effortlib as EL, workspace as W, pdfmini, docxw
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as D
from skqt import dochub as DH
from skqt import docstatus as DS
from skqt import mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Osprey"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)


def pdf(name, lines, folder=CD):
    p = os.path.join(folder, name); pdfmini.write(p, [lines], size=9); return p


OD = os.path.join(ED, "Library", "Our Documents"); os.makedirs(OD)


def word(name, lines):
    p = os.path.join(OD, name)
    d = docxw.Doc()
    for x in lines:
        d.para(x)
    d.save(p)
    return p


P1 = pdf("Osprey_Section_L.pdf", ["L.3 VOLUMES", "Volume I shall not exceed 50 pages."])
P2 = pdf("Osprey_Section_L_Amd1.pdf", ["L.3 VOLUMES", "Volume I shall not exceed 40 pages."])
P3 = pdf("Osprey_Section_L_Amd2.pdf", ["L.3 VOLUMES", "Volume I shall not exceed 30 pages."])
PS = pdf("Osprey_SOW.pdf", ["C.1 SCOPE", "The contractor shall operate the ground segment."])
PN = pdf("notes.pdf", ["Our notes", "Call the teammate."], ED)
W1 = word("Osprey Volume 1 v1.docx", ["1.1 Approach", "We operate the ground segment."])
W2 = word("Osprey Volume 1 v2.docx", ["1.1 Approach", "We operate and sustain the ground segment."])
LIST = os.path.join(ED, "Osprey_Effort_List.xlsx"); L = E.EffortList(LIST, "Osprey"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Osprey", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Osprey")
lib = EL.attach(DV.Library(ws.p("documents")).load(), LIST)
dL, _v = lib.add(P1, DI.read(P1), doc_name="Section L", role="matrix", initial="Sec L", dtype="Section L")
lib.add(P2, DI.read(P2), doc_id=dL["id"], label="Amd1")
lib.add(P3, DI.read(P3), doc_id=dL["id"], label="Amd2")
dS, _v = lib.add(PS, DI.read(PS), doc_name="Statement of Work", role="context", initial="SOW", dtype="SOW")
dN, _v = lib.add(PN, DI.read(PN), doc_name="Notes", category="ours")
dV, _v = lib.add(W1, DI.read(W1), doc_name="Volume 1 Technical", category="ours", label="Draft 1")
lib.add(W2, DI.read(W2), doc_id=dV["id"], label="Draft 2")
lib.doc(dV["id"])["draft"] = True
lib.save()
saved_before = open(lib.index_path, encoding="utf-8").read() if os.path.isfile(lib.index_path) else None

app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Osprey"); app.processEvents()
w.go("library"); app.processEvents()
pg = w.library_page
t = pg.table
lib = pg.lib


def col(c=0):
    return [t.item(r, c).text() for r in range(t.rowCount())]


def row_of(doc_id, version=None):
    for r in range(t.rowCount()):
        it = t.item(r, 0)
        if it.data(Qt.UserRole) == doc_id and it.data(DH.VERSION) == version:
            return r
    return -1


def seen(x):
    return x.isVisibleTo(w) and x.height() > 0 and x.width() > 0


# ------------------------------------------------------------------ no tabs; Customer Q&A and Data calls on Overview
check("Documents has no tabs of its own", "library" not in MW.TABS and w._tab_keys == [] and not seen(w.page_tabs), w._tab_keys)
check("Customer Q&A and Data calls are Overview's tabs", ("custqa", "Customer Q&A") in MW.TABS["home"]
      and ("datacalls", "Data calls") in MW.TABS["home"], MW.TABS["home"])
w.go("custqa"); app.processEvents()
check("... Customer Q&A opens under Overview, with its tab lit", w.stack.currentWidget() is w.custqa_page
      and w.step_btns["home"].isChecked() and w.page_title.text() == "Overview" and "custqa" in w._tab_keys
      and w.page_tabs.currentIndex() == w._tab_keys.index("custqa"), (w.page_title.text(), w._tab_keys))
w.go("compare"); app.processEvents()
check("What changed still opens, as a page of Documents with no tab row", w.stack.currentWidget() is w.pages["compare"]
      and w.step_btns["library"].isChecked() and w._tab_keys == [] and w.page_title.text() == "What changed",
      (w.page_title.text(), w._tab_keys))
w.go("library"); app.processEvents()

# ------------------------------------------------------------------ one row: three buttons, Show, Find; no More
vis = [b for b in pg.bar.commands if b.isVisibleTo(w)]
vis.sort(key=lambda b: b.mapTo(pg, b.rect().topLeft()).x())
check("the bar holds Add documents..., New folder and Move to..., in that order", [b.text() for b in vis]
      == ["Add documents...", "New folder", "Move to..."] and all(seen(b) for b in vis), [b.text() for b in vis])
check("... Add documents... is the main button", pg.bar.main is vis[0] and vis[0].property("variant") in ("primary", None)
      and vis[0].text() == "Add documents...")
check("there is no More, and nothing left in one", not pg.bar.b_more.isVisibleTo(w) and not pg.bar.more_menu.actions()
      and not pg.bar.b_export.isVisibleTo(w), [a.text() for a in pg.bar.more_menu.actions()])
ys = {x.mapTo(pg, x.rect().center()).y() // 12 for x in vis + [pg.show_f, pg.search]}
check("Show and Find are on the same row as the buttons, and can be seen", seen(pg.show_f) and seen(pg.search) and len(ys) == 1
      and pg.show_f.mapTo(pg, pg.show_f.rect().topLeft()).x() > vis[-1].mapTo(pg, vis[-1].rect().topLeft()).x()
      and pg.search.mapTo(pg, pg.search.rect().topLeft()).x() > pg.show_f.mapTo(pg, pg.show_f.rect().topLeft()).x(), ys)
check("... Show is named for a screen reader", pg.show_f.accessibleName() == "Show" and seen(pg.show_lbl) and pg.show_lbl.text() == "Show")
check("the All, Customer and Internal buttons are gone (they are in Show)", not getattr(pg, "side_btns", {})
      and [pg.show_f.itemText(i) for i in range(3)] == ["Everything", "From the customer", "Internal"],
      [pg.show_f.itemText(i) for i in range(pg.show_f.count())])
check("no sentence above the list", not pg.folder_lbl.isVisibleTo(w))

n_all = t.rowCount()
pg.show_f.setCurrentIndex(pg.show_f.findText("Internal")); app.processEvents()
names = [x.split("   ")[0] for x in col() if not x.startswith(" ")]
check("Show > Internal lists our own documents only", names == ["Notes", "Volume 1 Technical"] or sorted(names) == ["Notes", "Volume 1 Technical"], col())
pg.show_f.setCurrentIndex(0); app.processEvents()
w.go("ours"); app.processEvents()
check("a link to our own documents opens Documents with Show on Internal", w.stack.currentWidget() is pg
      and pg.show_f.currentText() == "Internal" and pg.doc_side == "ours", pg.show_f.currentText())
pg.show_f.setCurrentIndex(0); app.processEvents()
check("... and Everything shows them all again", t.rowCount() == n_all and pg.doc_side == "all")

# ------------------------------------------------------------------ the line under the list
check("under the list: the count, the effort's folder and the Trash, on one line that can be seen", seen(pg.foot)
      and "4 documents" in pg.foot.text() and "Open the effort's folder" in pg.foot.text() and "Trash" in pg.foot.text()
      and pg.foot.mapTo(pg, pg.foot.rect().topLeft()).y() > t.mapTo(pg, t.rect().bottomLeft()).y() - 2, pg.foot.text())
check("... its links can be reached with the keyboard", bool(pg.foot.textInteractionFlags() & Qt.LinksAccessibleByKeyboard))
dlg = DH.foot_go(pg, "trash", run=False)
check("... Trash opens the Trash", dlg is not None and dlg.windowTitle().startswith("Trash"), dlg)
check("... the folder link opens the effort's folder", DH.foot_go(pg, "folder", run=False) == "folder")

# ------------------------------------------------------------------ older versions: behind an arrow, indented, grey
rL, rV = row_of(dL["id"]), row_of(dV["id"])
vL = lib.doc(dL["id"])["versions"]; vV = lib.doc(dV["id"])["versions"]
check("a document that is not a draft opens with its older versions closed", rL >= 0 and row_of(dL["id"], vL[1]["id"]) < 0
      and row_of(dL["id"], vL[0]["id"]) < 0 and not DH.is_open(pg, lib.doc(dL["id"])), col())
check("... its row carries an arrow that says Show older versions", t.item(rL, 0).data(DH.ARROW) == "closed" and not t.item(rL, 0).icon().isNull()
      and "Show older versions" in (t.item(rL, 0).data(Qt.AccessibleTextRole) or "")
      and "Show older versions" in t.item(rL, 0).toolTip(), t.item(rL, 0).toolTip())
check("a draft opens with its older versions shown", DH.is_open(pg, lib.doc(dV["id"])) and row_of(dV["id"], vV[0]["id"]) == rV + 1
      and "Hide older versions" in (t.item(rV, 0).data(Qt.AccessibleTextRole) or ""), col())
check("a document with one version has no arrow", t.item(row_of(dS["id"]), 0).data(DH.ARROW) is None)
DH.toggle(pg, dL["id"]); app.processEvents()
rL = row_of(dL["id"])
check("the arrow opens them: newest first, under the document", row_of(dL["id"], vL[1]["id"]) == rL + 1
      and row_of(dL["id"], vL[0]["id"]) == rL + 2, col())
it = t.item(rL + 1, 0)
check("... each is indented and named by its version", it.text().startswith("        ") and it.text().strip() == "Amd1", repr(it.text()))


def lum(c):
    def ch(x):
        x = x / 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c.red()) + 0.7152 * ch(c.green()) + 0.0722 * ch(c.blue())


fg, bg = it.foreground().color(), D.color("surface")
ratio = (max(lum(fg), lum(bg)) + 0.05) / (min(lum(fg), lum(bg)) + 0.05)
check("... in grey that still reads (4.5 to 1 or better), on a row with no tint", fg != D.color("text") and ratio >= 4.5
      and it.background().style() == Qt.NoBrush, ratio)
check("... the document's row still counts its versions", "3 versions" in t.item(rL, 0).text(), t.item(rL, 0).text())
sent = []
t.setCurrentCell(rL, 0)
app.sendEvent(t, QKeyEvent(QEvent.KeyPress, Qt.Key_Left, Qt.NoModifier)); app.processEvents()
check("Left on the document's row closes them", not DH.is_open(pg, lib.doc(dL["id"])) and row_of(dL["id"], vL[1]["id"]) < 0)
t.setCurrentCell(row_of(dL["id"]), 0)
app.sendEvent(t, QKeyEvent(QEvent.KeyPress, Qt.Key_Right, Qt.NoModifier)); app.processEvents()
check("... and Right opens them", DH.is_open(pg, lib.doc(dL["id"])) and row_of(dL["id"], vL[1]["id"]) > 0)
check("opening and closing keeps the document selected", pg.current_id() == dL["id"])

# ------------------------------------------------------------------ Compare with, on the older version's row
rL = row_of(dL["id"]); last = t.columnCount() - 1
check("an older version's row offers Compare with the one after it", t.item(rL + 1, last).text() == "Compare with Amd2"
      and t.item(rL + 2, last).text() == "Compare with Amd1" and t.item(rL + 1, last).font().underline(),
      [t.item(rL + 1, last).text(), t.item(rL + 2, last).text()])
check("... and the newest row does not", "Compare" not in t.item(rL, last).text())
got = DH.compare(pg, rL + 2); app.processEvents()
check("Compare on a customer document's version opens What changed on those two", got == "versions"
      and w.stack.currentWidget() is w.pages["compare"] and w.compare_page.sel == (dL["id"], vL[0]["id"], vL[1]["id"]),
      (got, w.compare_page.sel))
w.go("library"); app.processEvents()
rV = row_of(dV["id"])
check("a draft's older row says Compare with Draft 2", t.item(rV + 1, last).text() == "Compare with Draft 2", t.item(rV + 1, last).text())
t.cellClicked.emit(rV + 1, last); app.processEvents()
check("... a click on it compares the two drafts' files", w.stack.currentWidget() is w.pages["compare"]
      and w.compare_space.tabs.currentIndex() == 1, w.compare_space.tabs.currentIndex())
w.go("library"); app.processEvents()

# ------------------------------------------------------------------ a double-click, or Enter, opens the file
rL = row_of(dL["id"])
t.cellDoubleClicked.emit(rL, 0); app.processEvents()
check("a double-click on a document opens its newest file", os.path.basename(pg.opened or "") == "Osprey_Section_L_Amd2.pdf", pg.opened)
t.cellDoubleClicked.emit(rL + 2, 0); app.processEvents()
check("... on an older version, that version's file", os.path.basename(pg.opened or "") == "Osprey_Section_L.pdf", pg.opened)
pg.opened = None
t.cellDoubleClicked.emit(rL + 1, last); app.processEvents()
check("... but not on Compare with (the click has done its work)", pg.opened is None, pg.opened)
t.setCurrentCell(row_of(dS["id"]), 0)
app.sendEvent(t, QKeyEvent(QEvent.KeyPress, Qt.Key_Return, Qt.NoModifier)); app.processEvents()
check("Enter opens the selected document's file", os.path.basename(pg.opened or "") == "Osprey_SOW.pdf", pg.opened)

# ------------------------------------------------------------------ the right-click repeats the row
pg.select(dL["id"])
m = DS.row_menu(pg, run=False)
words = [a.text() for a in m.actions() if a.text()]
check("right-click a document: Open, Rename..., Move to..., Compare with the one before, Replace the file..., Delete...",
      all(x in words for x in ("Open", "Rename...", "Move to...", "Compare with the one before", "Replace the file...",
                               "Hide older versions", "Delete...")) and words[0] == "Open", words)
pg.select(dS["id"])
words = [a.text() for a in DS.row_menu(pg, run=False).actions() if a.text()]
check("... with one version there is nothing to compare or show", "Compare with the one before" not in words
      and not any("older versions" in x for x in words), words)
m = DH.version_menu(pg, row_of(dL["id"]) + 2, run=False)
check("right-click an older version: Open, Compare with, Delete this version...", [a.text() for a in m.actions() if a.text()]
      == ["Open", "Compare with Amd1", "Delete this version..."], [a.text() for a in m.actions()])

# ------------------------------------------------------------------ New folder: where it says, never in Graphics by surprise
places = DH.places(pg)
check("New folder lists where it can go, and starts in Our Documents with nothing picked", ("ours", "") in [p for p, _n in places]
      and DH.default_place(pg, for_new=True) == ("ours", ""), (places, DH.default_place(pg, for_new=True)))
lib = pg.lib
sub = DH.new_folder(pg, name="Pricing", place=("ours", ""))
check("... the folder is made there on disk", sub == "Pricing" and os.path.isdir(os.path.join(lib.library_root, "Our Documents", "Pricing"))
      and not os.path.isdir(os.path.join(lib.library_root, "Graphics", "Pricing")), sub)
check("... and is a place to move to", ("ours", "Pricing") in [p for p, _n in DH.places(pg)])
pg.select(dN["id"])
check("with a document picked, New folder starts in that document's folder", DH.default_place(pg, for_new=True) == ("ours", ""))

# ------------------------------------------------------------------ Move to...: several rows together
n = DH.move_to(pg, place=("ours", "Pricing"), ids=[dN["id"], dV["id"]]); app.processEvents()
lib = pg.lib
check("Move to... moves the selected documents together", n == 2 and lib.doc(dN["id"]).get("folder") == "Pricing"
      and lib.doc(dV["id"]).get("folder") == "Pricing", (n, lib.doc(dN["id"]).get("folder")))
check("... and their files on disk", all(os.path.dirname(lib.path_of(v)).endswith(os.path.join("Our Documents", "Pricing"))
                                         for v in lib.doc(dV["id"])["versions"]), [lib.path_of(v) for v in lib.doc(dV["id"])["versions"]])
check("Move to... with nothing selected says so and moves nothing", (pg.table.clearSelection(), DH.move_to(pg, place=("ours", "")))[1] == 0)

# ------------------------------------------------------------------ a program: its two checks are buttons, an effort has neither
check("an effort's Documents does not show Check a Draft or Submission Check", not pg.b_check.isVisibleTo(w) and not pg.b_submit.isVisibleTo(w))
from skqt import programsview as PV, onefile as OF
PV.new_program(w, "Osprey Fleet"); app.processEvents()
w.go("library"); app.processEvents()
check("a program's Documents shows the two as buttons (there is no More to hold them)", pg.b_check.text() == OF.CHECK
      and pg.b_submit.text() == OF.SUBMIT and (pg.lib is None or not pg.lib.all or (seen(pg.b_check) and seen(pg.b_submit))))
from skqt.commandbar import MAX
check("... and the bar still holds five or fewer", len(pg.bar.commands) <= MAX, len(pg.bar.commands))

# ------------------------------------------------------------------ nothing saved changed shape
import json
docs = json.load(open(lib.index_path, encoding="utf-8")) if os.path.isfile(lib.index_path) else None
if docs is not None and saved_before is not None:
    was = json.loads(saved_before)
    keys = lambda x: sorted({k for d in (x.get("docs") if isinstance(x, dict) else x) or [] for k in d})   # noqa: E731
    check("the saved documents file has the keys it had (folder aside, which Move to set)", set(keys(docs)) - {"folder", "tags"} <= set(keys(was)) | {"role_by"},
          (keys(docs), keys(was)))

n = sum(checks)
print(f"QT DOCHUB 41700 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
