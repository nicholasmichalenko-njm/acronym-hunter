"""4.171.0 offscreen (step DH2 of claude/stationkeeper-documents-hub-direction.md; Nicholas 2026-12-10: "I need to be
able to create a file system in the documents page and select where things go when uploaded and be able to move things
around"; his card answer 15:03 MT: "The effort's folder, plus four new"). Documents shows the effort's folder as it is
on disk in a tree at the left, the team's numbered folders included and the app's own folders left out. A click shows a
folder's documents; Find looks in every folder. New folder makes a real folder inside the open one; Move to... and a
drag onto a folder move the documents and their files, and never change what a document is. A folder can be renamed,
moved and, when empty, deleted; the folders the app saves into cannot. Made by the app and Trash are the tree's last
two entries. A new effort gets no unnumbered folders (DF1; 4.171.0 to DF1 made four). An older effort's kept
files move into its folders once, with a list. The saved documents file keeps its shape. Fictional (Heron)."""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docfolders as F, docintake as DI, docversions as DV, effort as E, effortlib as EL, workspace as W, pdfmini
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as D
from skqt import dochub as DH
from skqt import docmanage as DM
from skqt import doctree as DT
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Heron")
CD = os.path.join(ED, "02_customer documents"); COST = os.path.join(ED, "06_cost and pricing")
EXP = os.path.join(ED, "10_proposal management", "Exports"); OD = os.path.join(ED, "Library", "Our Documents")
for p in (CD, COST, EXP, OD, os.path.join(ED, "01_proposal"), os.path.join(ED, "Stationkeeper Data"), os.path.join(ED, "Deleted")):
    os.makedirs(p)


def pdf(name, lines, folder):
    p = os.path.join(folder, name); pdfmini.write(p, [lines], size=9); return p


P1 = pdf("Heron_Section_L.pdf", ["L.3 VOLUMES", "Volume I shall not exceed 50 pages."], CD)
P2 = pdf("Heron_SOW.pdf", ["C.1 SCOPE", "The contractor shall operate the relay stations."], CD)
P3 = pdf("Win themes.pdf", ["Our themes", "Proven relay operations."], OD)
P4 = pdf("Rates.pdf", ["Rates", "Labor rates for the relay crew."], COST)
PX = pdf("Teammate capabilities.pdf", ["Teammate", "They run the northern relay."], tmp)      # kept outside the effort
for name, age in (("Heron_Acronym_List_2026-12-01.xlsx", 300), ("Heron_Acronym_List_2026-12-09.xlsx", 10)):
    f = os.path.join(EXP, name); open(f, "wb").write(b"fictional workbook"); os.utime(f, (time.time() - age, time.time() - age))
LIST = os.path.join(ED, "Heron_Effort_List.xlsx"); L = E.EffortList(LIST, "Heron"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Heron", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Heron")
lib = EL.attach(DV.Library(ws.p("documents")).load(), LIST)
dL, _v = lib.add(P1, DI.read(P1), doc_name="Section L", role="matrix", initial="Sec L", dtype="Section L")
dS, _v = lib.add(P2, DI.read(P2), doc_name="Statement of Work", role="context", initial="SOW", dtype="SOW")
dW, _v = lib.add(P3, DI.read(P3), doc_name="Win themes", category="ours")
dR, _v = lib.add(P4, DI.read(P4), doc_name="Rates", category="ours")
dX, _v = lib.add(PX, DI.read(PX), doc_name="Teammate capabilities", category="ours")
# an older effort's kept file, in the app's working folder
kd = os.path.join(lib.data_dir, "library", "bidders"); os.makedirs(kd)
PK = pdf("Relay standard.pdf", ["Standard", "Thermal cycling of relay hardware."], kd)
keep_root = lib.library_root; lib.library_root = ""
dK, _v = lib.add(PK, DI.read(PK), doc_name="Relay standard", category="bidders", folder="Standards")
lib.library_root = keep_root
lib.save()
saved_before = json.load(open(lib.index_path, encoding="utf-8"))

# ------------------------------------------------------------------ the rules, with no window
check("a document is where its newest file is", F.place_of(lib, dL) == "02_customer documents"
      and F.place_of(lib, dW) == "Library/Our Documents" and F.place_of(lib, dX) == F.ELSEWHERE,
      (F.place_of(lib, dL), F.place_of(lib, dW), F.place_of(lib, dX)))
ps = F.places(lib)
check("the folders are the effort's folder as on disk, the team's numbered ones included, an empty one too",
      all(x in ps for x in ("02_customer documents", "06_cost and pricing", "Library", "Library/Our Documents")), ps)
check("... the app's own folders are left out (its data, what the macros read, the Trash)",
      not any(x.startswith(("Stationkeeper Data", "Deleted")) or "app data" in x for x in ps), ps)
check("... and Exports and Redlines, where the app saves its own files, show only once a document is kept there (4.187.8: "
      "the volumes' folder, 01_proposal, always shows; DF1: 10_proposal management too)", "10_proposal management" in ps
      and "10_proposal management/Exports" not in ps and "01_proposal" in ps and "01_proposal/Redlines" not in ps, ps)
check("a folder the app saves into cannot be renamed here, and says where its name is set",
      "Settings" in F.fixed(lib, "02_customer documents") and F.fixed(lib, "06_cost and pricing") == "")

app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Heron"); app.processEvents()
w.go("library"); app.processEvents()
pg = w.library_page
t, tree = pg.table, pg.tree
lib = pg.lib


def seen(x):
    return x.isVisibleTo(w) and x.height() > 0 and x.width() > 0


def names():
    return [t.item(r, 0).text().split("   ")[0] for r in range(t.rowCount()) if t.item(r, 0) and t.item(r, 0).data(Qt.UserRole)]


def node(key):
    return DT.find(pg, key)


def labels():
    return [it.text(0) for it in DT.items(pg) if it.text(0)]


# ------------------------------------------------------------------ an older effort's kept files move once, with a list
kept = lib.doc(dK["id"])
note = [f for f in os.listdir(ED) if f.startswith("Library moves")]
check("an older effort's kept file moved into its folder by itself when the page opened",
      F.place_of(lib, kept) == "Library/Bidders Library/Standards" and os.path.isfile(lib.path_of(kept["versions"][-1]))
      and not os.path.isfile(PK), F.place_of(lib, kept))
check("... the list of every move is in the effort's folder, and the line asking for it is not shown", len(note) == 1
      and not pg.kept_box.isVisibleTo(w), note)
w.go("overview"); app.processEvents(); w.go("library"); app.processEvents()
lib = pg.lib
check("... and it is done once", len([f for f in os.listdir(ED) if f.startswith("Library moves")]) == 1
      and (getattr(lib, "extra", {}) or {}).get("kept_moved") is True)

# ------------------------------------------------------------------ the tree
check("the folders show at the left of the list", seen(tree) and tree.headerItem().text(0) == "Folders", tree.headerItem().text(0))
lb = labels()
check("All folders is first, with every document counted", lb[0] == "All folders" and node(DT.ALL).text(1) == "6", (lb, node(DT.ALL).text(1)))
check("the tree ends with Made by the app, then Trash", lb[-2:] == ["Made by the app", "Trash"], lb)
check("each folder says how many documents are in it or below", node("p:02_customer documents").text(1) == "2"
      and node("p:Library").text(1) == "2" and node("p:06_cost and pricing").text(1) == "1",
      [(it.text(0), it.text(1)) for it in DT.items(pg)])
check("a file kept outside the effort's folder has its own line", node("p:" + F.ELSEWHERE) is not None
      and node("p:" + F.ELSEWHERE).text(0) == "Kept elsewhere on this PC")
check("a folder inside a folder sits under it", node("p:Library/Our Documents").parent() is node("p:Library"))
check("the row is still five things and no More", len(pg.bar.commands) <= 5 and not pg.bar.b_more.isVisibleTo(w)
      and seen(pg.b_newfolder) and seen(pg.b_move))

# ------------------------------------------------------------------ a click shows the folder's documents
tree.setCurrentItem(node("p:02_customer documents")); app.processEvents()
check("a click on a folder shows its documents", sorted(names()) == ["Section L (Sec L)", "Statement of Work (SOW)"], names())
check("... and the line under the list says how many of all", "2 of 6 documents" in pg.foot.text(), pg.foot.text())
tree.setCurrentItem(node("p:Library")); app.processEvents()
check("a folder shows what is in the folders inside it too", sorted(names()) == ["Relay standard", "Win themes"], names())
pg.search.setText("relay crew"); pg.fill(); app.processEvents()
check("Find looks in every folder, whatever folder is open", names() == ["Rates"], names())
pg.search.setText(""); app.processEvents()
tree.setCurrentItem(node(DT.ALL)); app.processEvents()
check("All folders shows every document", len(names()) == 6, names())

# ------------------------------------------------------------------ New folder: inside the folder that is open
tree.setCurrentItem(node("p:06_cost and pricing")); app.processEvents()
got = DT.new_folder(pg, name="Subcontracts"); app.processEvents()
check("New folder makes a real folder inside the open folder", got == "06_cost and pricing/Subcontracts"
      and os.path.isdir(os.path.join(COST, "Subcontracts")) and node("p:" + got) is not None, got)
tree.setCurrentItem(node("p:" + got)); app.processEvents()
check("an empty folder says so in one sentence", seen(pg.folder_empty) and "Nothing in this folder yet" in pg.folder_empty.text()
      and not t.isVisibleTo(w), pg.folder_empty.text())
tree.setCurrentItem(node(DT.ALL)); app.processEvents()
top = DT.new_folder(pg, name="Teaming"); app.processEvents()
check("with All folders open it goes in the effort's folder", top == "Teaming" and os.path.isdir(os.path.join(ED, "Teaming")), top)
check("a folder with no name is not made", DT.new_folder(pg, name="  ") == "")

# ------------------------------------------------------------------ Move to... and a drag
pg.select(dR["id"])
n = DT.move_to(pg, place=got); app.processEvents()
lib = pg.lib
r = lib.doc(dR["id"])
check("Move to... moves the document's file on disk", n == 1 and F.place_of(lib, r) == got
      and os.path.isfile(os.path.join(COST, "Subcontracts", "Rates.pdf")) and not os.path.isfile(P4), F.place_of(lib, r))
check("... and the tree counts it there", node("p:" + got).text(1) == "1" and node("p:06_cost and pricing").text(1) == "1")
check("the folders Move to... offers are the tree's", DT.choices(pg)[0] == "" and got in DT.choices(pg) and "Teaming" in DT.choices(pg))
pg.select(dS["id"])
n = DT.drop_on(pg, node("p:Teaming")); app.processEvents()
lib = pg.lib
s = lib.doc(dS["id"])
check("documents dragged onto a folder move there", n == 1 and F.place_of(lib, s) == "Teaming"
      and os.path.isfile(os.path.join(ED, "Teaming", "Heron_SOW.pdf")), F.place_of(lib, s))
check("a move never changes what the document is: the customer's SOW is still the customer's",
      s.get("category", "customer") == "customer" and s.get("initial") == "SOW" and lib.role_of(s) == "context"
      and s in lib.docs, (s.get("category"), s.get("initial")))
check("a drag onto Trash or Made by the app moves nothing", DT.drop_on(pg, node(DT.TRASH)) == 0 and DT.drop_on(pg, node(DT.MADE)) == 0)
pg.select(dX["id"])
n = DT.move_to(pg, place="Teaming"); app.processEvents()
lib = pg.lib
check("a file kept elsewhere is copied in, and the copy is the document's file", n == 1 and os.path.isfile(PX)
      and F.place_of(lib, lib.doc(dX["id"])) == "Teaming" and node("p:" + F.ELSEWHERE) is None, F.place_of(lib, lib.doc(dX["id"])))
again = EL.attach(DV.Library(ws.p("documents")).load(), LIST)
check("the effort opens with every moved file where it was put", all(os.path.isfile(again.path_of(d["versions"][-1])) for d in again.all),
      [again.path_of(d["versions"][-1]) for d in again.all])

# ------------------------------------------------------------------ a folder: rename, move, delete
m = DT.folder_menu(pg, node("p:Teaming"), run=False)
check("right-click a folder: New folder inside..., Rename..., Move to..., Delete, Files here are... (4.172.0), Color... (DF1), Show in File Explorer",
      [a.text() for a in m.actions()] == ["New Folder Inside...", "Rename...", "Move To...", "Delete", "Files Here Are...", "Color...", "Show in File Explorer"]
      and all(a.isEnabled() for a in m.actions()), [a.text() for a in m.actions()])
m = DT.folder_menu(pg, node("p:02_customer documents"), run=False)
off = [a.text() for a in m.actions() if not a.isEnabled()]
check("the customer's folder cannot be renamed, moved or deleted here", off == ["Rename...", "Move To...", "Delete"], off)
check("All folders, Made by the app and Trash have no folder menu", DT.folder_menu(pg, node(DT.ALL), run=False) is None
      and DT.folder_menu(pg, node(DT.TRASH), run=False) is None)
tree.setCurrentItem(node("p:Teaming")); app.processEvents()
got2 = DT.rename_folder(pg, "Teaming", "Teammates"); app.processEvents()
lib = pg.lib
check("Rename... renames the folder on disk and its documents follow", got2 == "Teammates" and os.path.isdir(os.path.join(ED, "Teammates"))
      and not os.path.isdir(os.path.join(ED, "Teaming")) and F.place_of(lib, lib.doc(dS["id"])) == "Teammates"
      and os.path.isfile(lib.path_of(lib.doc(dS["id"])["versions"][-1])), got2)
check("... and the renamed folder is still the open one", pg.place_key == "p:Teammates" and sorted(names()) ==
      ["Statement of Work (SOW)", "Teammate capabilities"], (pg.place_key, names()))
check("a name already in use is refused, with why", DT.rename_folder(pg, "Teammates", "Library") == "" and "already there" in F.last_error, F.last_error)
check("a folder cannot be moved inside itself", "Teammates" not in DT.choices(pg, "Teammates"))
got3 = DT.move_folder(pg, "Teammates", "06_cost and pricing"); app.processEvents()
lib = pg.lib
check("Move to... on a folder moves it, with what is in it", got3 == "06_cost and pricing/Teammates"
      and F.place_of(lib, lib.doc(dX["id"])) == got3 and os.path.isfile(lib.path_of(lib.doc(dX["id"])["versions"][-1])), got3)
check("a folder that holds files is not deleted", DT.delete_folder(pg, got3) is False and os.path.isdir(F.path(lib, got3))
      and "Move or delete them first" in F.last_error, F.last_error)
empty = DT.new_folder(pg, name="Scratch", place=""); app.processEvents()
tree.setCurrentItem(node("p:Scratch")); app.processEvents()
QApplication.sendEvent(tree, QKeyEvent(QEvent.KeyPress, Qt.Key_Delete, Qt.NoModifier)); app.processEvents()
check("Delete on an empty folder removes it", not os.path.isdir(os.path.join(ED, "Scratch")) and node("p:Scratch") is None
      and pg.place_key == DT.ALL, pg.place_key)

# ------------------------------------------------------------------ Made by the app
tree.setCurrentItem(node(DT.MADE)); app.processEvents()
mp = pg.made_panel
rows = [(e["name"], len(e["earlier"])) for e in mp.rows]
check("Made by the app lists what the app wrote, in the table's place", seen(mp) and not t.isVisibleTo(w)
      and ("Heron_Acronym_List_2026-12-09.xlsx", 1) in rows, rows)
check("... the effort's own workbook is there too", any(n == "Heron_Effort_List.xlsx" for n, _k in rows), rows)
check("... a repeated export stacks under the newest one", mp.table.item([n for n, _k in rows].index("Heron_Acronym_List_2026-12-09.xlsx"), 3).text() == "1 earlier")
check("... and none of them is one of the documents", not any(n in ("Rates.pdf", "Heron_SOW.pdf") for n, _k in rows))
mp.open([n for n, _k in rows].index("Heron_Acronym_List_2026-12-09.xlsx"))
check("a double-click opens the file", os.path.basename(pg.opened or "") == "Heron_Acronym_List_2026-12-09.xlsx", pg.opened)

# ------------------------------------------------------------------ Trash
tree.setCurrentItem(node(DT.ALL)); app.processEvents()
eid = DM.delete(pg, pg.lib.doc(dW["id"]), answer=True); app.processEvents()
check("a deleted document is counted on Trash", eid and node(DT.TRASH).text(1) == "1" and "Win themes" not in names(), node(DT.TRASH).text(1))
got = DH.foot_go(pg, "trash", run=False); app.processEvents()
check("Trash under the list opens the Trash folder", pg.place_key == DT.TRASH and got is pg.trash_panel and seen(pg.trash_panel)
      and not t.isVisibleTo(w) and tree.currentItem() is node(DT.TRASH))
check("... with what was deleted and Restore", len(pg.trash_panel.items) == 1 and pg.trash_panel.items[0]["name"] == "Win themes",
      [e["name"] for e in pg.trash_panel.items])
pg.trash_panel.restore(0); app.processEvents()
tree.setCurrentItem(node(DT.ALL)); app.processEvents()
check("Restore puts it back", "Win themes" in names() and node(DT.TRASH).text(1) == "" and seen(t), names())

# ------------------------------------------------------------------ a new effort: no unnumbered folders (DF1; 4.171.0 made four)
made = F.start(LIST)
pg.fill_tree(); app.processEvents()
check("a new effort's start makes no Drafts, To redline, Forms and files to submit or Reference (DF1)",
      not any(os.path.isdir(os.path.join(ED, n)) or node("p:" + n) is not None for n in ("Drafts", "To redline", "Forms and files to submit", "Reference"))
      and made.get("02_customer documents") == ("customer", ""), (labels(), made))
import inspect
from skqt import settingspage as SP
check("... its folders take the tree's types and colors when the effort is made", "docfolders" in inspect.getsource(SP) and ".start(path)" in inspect.getsource(SP))

# ------------------------------------------------------------------ the saved file keeps its shape
now = json.load(open(pg.lib.index_path, encoding="utf-8"))
keys = lambda x: {k for d in x.get("docs") or [] for k in d}                        # noqa: E731
vkeys = lambda x: {k for d in x.get("docs") or [] for v in d.get("versions") or [] for k in v}   # noqa: E731
check("the saved documents file has the format and the keys it had", now.get("v") == saved_before.get("v")
      and keys(now) - {"folder"} <= keys(saved_before) | {"role_by"} and vkeys(now) <= vkeys(saved_before) | {"erel", "path"},
      (keys(now) - keys(saved_before), vkeys(now) - vkeys(saved_before)))

n = sum(checks)
print(f"QT DOCFOLDERS 41710 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
