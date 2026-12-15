"""DF1 offscreen (claude/stationkeeper-documents-hub-direction.md, "A new effort's default folders"; Nicholas 2026-12-15:
"01_Proposal is top. I don't need any of those with titles that do not preeced with a number", "I want folder icons
next to the folders in documents and I want to be able to change the folder colors", "I want to define that upon upload
and should still have the flexibility to move if needed"; his cards: "Keep, capitalized like 01_Proposal", "Yes, a Type
column in Settings", "Settings, change on Documents", "From a set of named colors"; approved 14:41 MT).

The built-in tree is 01_Proposal to 11_Submission Confirmation and Results, capitalized; a new effort gets no unnumbered
folders. Each folder of the tree has a Type and a Color in Settings > Folders and file names, saved as format 2; a new
effort's folders start with them. Documents shows a folder icon in each folder's color and Color... on a folder's
right-click changes it for that effort; the color follows a rename and goes with a delete. An effort made before keeps
its Drafts, To redline, Forms and files to submit and Reference with their types (its documents file of format 3 is read
so). A draft's folder is asked when it is filed, starting in 01_Proposal; its volume never comes from its folder.
10_Proposal Management shows on Documents even when empty. Fictional (Heron)."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docfolders as F, docversions as DV, effort as E, effortfolders as EF, effortlib as EL, folderplan as FP
import foldercolors as FC, formats as FM, typemarks as T, workspace as W
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as D
from skqt import doctree as DT
from skqt import foldericons as FI
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)

# ------------------------------------------------------------------ the built-in tree
want = ["01_Proposal", "01_Proposal/Redlines", "02_Customer Documents", "03_Briefings and Approvals", "04_RFIs and White Papers",
        "05_Program Management", "06_Cost and Pricing", "07_Tech Engineering", "08_Operations and Supply Chain", "09_Contracts",
        "10_Proposal Management", "10_Proposal Management/Exports", "11_Submission Confirmation and Results"]
plan = FP.default()
check("the built-in tree is the eleven numbered folders, capitalized, with Redlines and Exports", [t["path"] for t in plan["tree"]] == want,
      [t["path"] for t in plan["tree"]])
check("... only 02_Customer Documents gives a type, and no folder has a color", {t["path"]: t["type"] for t in plan["tree"] if t["type"]}
      == {"02_Customer Documents": "customer"} and not any(t["color"] for t in plan["tree"]))
check("the ten named colors, in his order", [FC.NAMES[k] for k in FC.ORDER] == ["Blue", "Pink", "Red", "Gold", "Green", "White", "Black",
                                                                               "Purple", "Orange", "Grey"])

# a format 1 file (no type, no color) reads: the customer's folder gives Customer document, the rest none
json.dump({"tree": [{"path": "01_proposal", "role": "volumes"}, {"path": "02_customer documents", "role": "customer"},
                    {"path": "05_cost", "role": ""}]}, open(os.path.join(cfg, FP.FILE), "w"))
old = FP.load(cfg)
check("a format 1 plan reads: its customer folder gives Customer document, the others none, no colors",
      [(t["path"], t["type"], t["color"]) for t in old["tree"][:3]] == [("01_proposal", "", ""), ("02_customer documents", "customer", ""),
                                                                         ("05_cost", "", "")], old["tree"][:3])
# his own tree: a color team folder under 01_Proposal that gives Draft, colored Pink; a type and color for 09
mine = FP.default()
mine["tree"].insert(1, {"path": "01_Proposal/Pink Team", "role": "", "type": "draft", "color": "pink"})
next(t for t in mine["tree"] if t["path"] == "09_Contracts").update(type="redline", color="gold")
mine["tree"][0]["color"] = "blue"
mine["tree"].append({"path": "12_Bad", "role": "", "type": "nonsense", "color": "teal"})
FP.save(cfg, mine)
saved = json.load(open(os.path.join(cfg, FP.FILE), encoding="utf-8"))
check("the plan saves as format 2 with each folder's type and color", saved["format"] == FM.number("folder plan") == 2
      and {"path": "01_Proposal/Pink Team", "role": "", "type": "draft", "color": "pink"} in saved["tree"], saved["format"])
P = FP.current()
check("... and reads back; a type or color it does not know is none", next(t for t in P["tree"] if t["path"] == "12_Bad")
      == {"path": "12_Bad", "role": "", "type": "", "color": ""}
      and next(t for t in P["tree"] if t["path"] == "09_Contracts")["color"] == "gold")

# ------------------------------------------------------------------ a new effort
efforts = os.path.join(tmp, "Efforts")
LIST, _up = EF.new_list_path(efforts, "Heron", {"Effort": "Heron"})
os.makedirs(os.path.dirname(LIST)); L = E.EffortList(LIST, "Heron"); L.pending = True; L.save()
made = EF.create_all(LIST, {"Effort": "Heron"})
got = F.start(LIST)
root = EF.root(LIST)
tops = sorted(x for x in os.listdir(root) if os.path.isdir(os.path.join(root, x)) and not x.endswith("app data"))
check("a new effort gets the numbered folders and no unnumbered ones", tops == sorted(w for w in [t["path"] for t in P["tree"]] if "/" not in w),
      tops)
check("... no Drafts, To redline, Forms and files to submit or Reference", not any(n in tops for n in T.OLD_STARTERS), tops)
ws = W.Workspace(W.data_dir_for(LIST), "Heron")
lib = EL.attach(DV.Library(ws.p("documents")).load(), LIST)
check("its folders start with the tree's types", T.folder_type(lib, "01_Proposal/Pink Team") == "draft" and T.gives(lib, "09_Contracts") == "redline"
      and T.gives(lib, "02_Customer Documents") == "customer" and T.gives(lib, "05_Program Management") == "", (lib.extra, got))
check("... and colors", FC.of(lib, "01_Proposal") == "blue" and FC.of(lib, "01_Proposal/Pink Team") == "pink" and FC.of(lib, "06_Cost and Pricing") == "")
check("... a folder's name alone gives no type now (Reference made by hand)", F.new_folder(lib, "", "Reference") == "Reference"
      and T.gives(lib, "Reference") == "")
check("10_Proposal Management shows even when empty; Exports and Redlines do not", "10_Proposal Management" in F.places(lib)
      and "10_Proposal Management/Exports" not in F.places(lib) and "01_Proposal/Redlines" not in F.places(lib), F.places(lib))
lib.save()
check("the documents file is saved as format 4", json.load(open(lib.index_path, encoding="utf-8"))["v"] == DV.INDEX_FORMAT == 4
      == FM.number("effort documents"))

# ------------------------------------------------------------------ an effort made before (format 3)
OLDROOT = os.path.join(tmp, "Kite"); os.makedirs(os.path.join(OLDROOT, "Drafts", "Volume 1")); os.makedirs(os.path.join(OLDROOT, "02_customer documents"))
OLIST = os.path.join(OLDROOT, "Kite_Effort_List.xlsx")
odir = os.path.join(W.data_dir_for(OLIST), "documents"); os.makedirs(odir)
json.dump({"v": 3, "docs": [], "categories": [], "folder_types": {"Reference": ""}}, open(os.path.join(odir, "index.json"), "w"))
olib = EL.attach(DV.Library(odir).load(), OLIST)
check("an older effort keeps its Drafts, To redline, Forms and files to submit types", T.gives(olib, "Drafts") == "draft"
      and T.gives(olib, "To redline") == "redline" and T.gives(olib, "Forms and files to submit") == "submit")
check("... a type it had set for one of them is kept as it was", T.gives(olib, "Reference") == "")
check("... a folder inside Drafts gives Draft, and names no volume", T.gives(olib, "Drafts/Volume 1") == "draft" and not hasattr(T, "volume_of_place"))
check("... its 02_customer documents is the customer's folder, spelled as on disk", T.gives(olib, "02_customer documents") == "customer"
      and "02_customer documents" in F.role_places(olib, ("customer",)), F.role_places(olib, ("customer",)))

# ------------------------------------------------------------------ colors follow the folder
FC.set_color(lib, "06_Cost and Pricing", "green"); F.new_folder(lib, "06_Cost and Pricing", "Rates")
FC.set_color(lib, "06_Cost and Pricing/Rates", "black")
to = F.rename(lib, "06_Cost and Pricing", "06_Cost")
check("a renamed folder keeps its color, and the folders inside it theirs", to == "06_Cost" and FC.of(lib, "06_Cost") == "green"
      and FC.of(lib, "06_Cost/Rates") == "black" and FC.of(lib, "06_Cost and Pricing") == "", lib.extra.get("folder_colors"))
F.delete(lib, "06_Cost")
check("... a deleted folder's color goes with it", "06_Cost" not in (lib.extra.get("folder_colors") or {})
      and "06_Cost/Rates" not in (lib.extra.get("folder_colors") or {}))
check("a color the app does not know is refused", not FC.set_color(lib, "09_Contracts", "teal"))

# ------------------------------------------------------------------ Documents
E.Registry(os.path.join(cfg, "efforts.json")).put("Heron", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Heron"); app.processEvents()
w.go("library"); app.processEvents()
pg = w.library_page
if pg.lib is not None and not pg.lib.all:                 # the tree shows once a document is there
    p0 = os.path.join(root, "02_Customer Documents", "Heron notes.txt"); open(p0, "w").write("The contractor shall relay.")
pg.fill_tree(); app.processEvents()
it = DT.find(pg, "p:01_Proposal")
icon_key = lambda c: FI.icon(c).pixmap(16, 16).toImage().pixelColor(8, 10).name()   # noqa: E731
check("each folder shows a folder icon in its color", it is not None and not it.icon(0).isNull()
      and it.icon(0).pixmap(16, 16).toImage().pixelColor(8, 10).name() == icon_key("blue"),
      it.icon(0).pixmap(16, 16).toImage().pixelColor(8, 10).name() if it else None)
it9 = DT.find(pg, "p:05_Program Management")
check("... a folder with no color shows the plain grey one", it9 is not None and it9.icon(0).pixmap(16, 16).toImage().pixelColor(8, 10).name()
      == icon_key(""))
check("... Black is drawn with a light outline", FI.icon("black").pixmap(16, 16).toImage().pixelColor(1, 9).lightness() > 120)
m = DT.folder_menu(pg, it9, run=False)
sub = next((a.menu() for a in m.actions() if a.text() == "Color..."), None)
check("a folder's right-click has Color..., with No color and the ten named, the folder's own ticked", sub is not None
      and [a.text() for a in sub.actions() if a.text()] == ["No color"] + [FC.NAMES[k] for k in FC.ORDER]
      and [a.text() for a in sub.actions() if a.isChecked()] == ["No color"])
next(a for a in sub.actions() if a.text() == "Purple").trigger(); app.processEvents()
it9 = DT.find(pg, "p:05_Program Management")
check("... picking one colors that folder for this effort", FC.of(pg.lib, "05_Program Management") == "purple"
      and it9.icon(0).pixmap(16, 16).toImage().pixelColor(8, 10).name() == icon_key("purple"))
check("... and the team's tree in Settings is not changed", next(t for t in FP.current()["tree"] if t["path"] == "05_Program Management")["color"] == "")

# ------------------------------------------------------------------ Settings > Folders and file names
from skqt.folderplanview import FolderPlanCard
card = FolderPlanCard(w)
check("the tree in Settings has Type and Color columns, not more buttons", [card.tree.headerItem().text(c) for c in range(4)]
      == ["Folder", "Its job", "Type", "Color"])
rows = card.tree_rows()
check("... each row shows its folder's type and color", {"path": "01_Proposal/Pink Team", "role": "", "type": "draft", "color": "pink"} in rows, rows[:3])
pink = next(x for x in card._items() if card._path(x) == "01_Proposal/Pink Team")
card.tree.itemWidget(pink, 3).setCurrentIndex(card.tree.itemWidget(pink, 3).findData("red"))
card.tree.setCurrentItem(pink); card.move(1)
check("... moving a row keeps its job, type and color", next(r for r in card.tree_rows() if r["path"] == "01_Proposal/Pink Team")
      == {"path": "01_Proposal/Pink Team", "role": "", "type": "draft", "color": "red"}, card.tree_rows()[:3])
check("... and Save keeps them", card.save() and next(t for t in FP.current()["tree"] if t["path"] == "01_Proposal/Pink Team")["color"] == "red")

# ------------------------------------------------------------------ Add documents: Put in for a type
from skqt import adddocs as AD
dlg = AD.AddDialog(pg, [], pg.lib, None, None, (), kind="draft")
check("Add documents for a Draft starts in the folder that gives Draft", dlg.put.currentData() == "01_Proposal/Pink Team", dlg.put.currentData())
dlg.put.setCurrentIndex(dlg.put.findData("05_Program Management")); app.processEvents()
dlg.type.setCurrentIndex(dlg.type.findData("redline")); app.processEvents()
check("... picking a Type moves Put in to the folder that gives it", dlg.put.currentData() == "09_Contracts", dlg.put.currentData())
FP.save(cfg, FP.default()); pg.lib.extra["folder_types"].pop("01_Proposal/Pink Team", None); pg.lib.save()
dlg2 = AD.AddDialog(pg, [], pg.lib, None, None, (), kind="draft")
check("... with no folder that gives Draft, a Draft starts in 01_Proposal", dlg2.put.currentData() == "01_Proposal", dlg2.put.currentData())
dlg.deleteLater(); dlg2.deleteLater()

# ------------------------------------------------------------------ File as the next draft asks the folder
import draftoffer as DO
from skqt import draftoffers as DOS
asked = []
DOS.ASK = lambda offer, first: asked.append(first) or "03_Briefings and Approvals"
vf = os.path.join(tmp, "Heron volumes"); os.makedirs(vf)
import docx as _docx
doc = _docx.Document(); doc.add_paragraph("1.0 Approach. Our relay crew operates the stations."); doc.save(os.path.join(vf, "Heron Draft.docx"))
import draftvols as DVL
offer = {"volume": "", "path": os.path.join(vf, "Heron Draft.docx"), "doc": ""}
check("the folder question starts in 01_Proposal for a new draft", DO.default_place(pg.lib, offer) == "01_Proposal", DO.default_place(pg.lib, offer))
DVL_folders = DVL.folders
DVL.folders = lambda _ws: {DVL.LOOSE: vf}
n = pg.offer.file() if hasattr(pg, "offer") else DO.file_all(w.ws, None, ask=DOS.ASK)
app.processEvents()
lib2 = DV.Library(w.ws.p("documents")).load(); EL.attach(lib2, LIST)
dd = next((d for d in lib2.all if d.get("draft")), None)
check("File as the next draft asks where the file goes, and files it there", n == 1 and asked == ["01_Proposal"] and dd is not None
      and F.place_of(lib2, dd) == "03_Briefings and Approvals", (n, asked, dd and F.place_of(lib2, dd)))
check("... its volume is not taken from the folder", dd is not None and not dd.get("volume"), dd and dd.get("volume"))
DVL.folders = DVL_folders; DOS.ASK = None

n = sum(checks)
print(f"QT DEFFOLDERS 41980 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
