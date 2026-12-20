"""4.172.0 offscreen (step DH3 of claude/stationkeeper-documents-hub-direction.md; Nicholas 2026-12-10: "documents
should be able to be categorized by type", "how each document is assigned is what affects what tools use it and how";
his card answer D5: "Eight fixed types"). Each document's row shows its type as a tag with its word; a click on the tag
changes it; Used by names the tool that reads the file and opens it; Show lists one type. A folder may give a type: a
file that comes into it takes that type, a file moved later keeps its own. The saved words do not change (role,
returns, draft); Effort outline and Effort template are two new keys. Fictional (Heron)."""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docfolders as F, typemarks as T, docxw, effortfolders as EF, pdfmini
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as D
from skqt import docfocus as DF
from skqt import docstatus as DS
from skqt import doctree as DT
from skqt import typetags as DTY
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


# ------------------------------------------------------------------ the rules, with no window
check("the eight types, in the page's order", [n for _k, n in T.TYPES] == ["Customer document", "Draft", "To redline", "Form to fill in",
      "File to submit", "Effort outline", "Effort template", "Reference"])
check("each type feeds one tool, and Reference none", T.used_by(["customer"]) == [("Shred", "assign")] and T.used_by(["redline"]) == [("Redlining", "redline")]
      and T.used_by(["fill", "submit"]) == [("Deliverables", "deliverables")] and T.used_by(["outline"]) == [("Outline", "outline")]
      and T.used_by(["template"]) == [("Setup", "setups")] and T.used_by(["reference"]) == []
      and [n for n, _p in T.used_by(["draft"])] == ["Acronyms", "Drafts"])

cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
_MW = __import__("skqt.mainwin", fromlist=["RAIL"])
_pages = dict(_MW.RAIL[0][1]); _pages.update({k: t for tabs in _MW.TABS.values() for k, t in tabs})   # MP1: a menu entry or one of its tabs
check("every tool a type names is a page of the menu", all(p in _pages for ts in T.USED_BY.values() for _n, p in ts),
      [p for ts in T.USED_BY.values() for _n, p in ts])
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
root = EF.root(w.effort_path)
CUST = EF.folder(LIST, "customer", make=False)
w.go("library"); app.processEvents()
pg = w.library_page; pg.refresh(); app.processEvents()
t = pg.table
lib = pg.lib

check("a new effort's folders: the customer's folder gives Customer document; any other gives none until one is set (DF1)",
      T.gives(lib, F.rel(lib, CUST)) == "customer" and all(T.gives(lib, p) == "" for p in F.places(lib) if p != F.rel(lib, CUST)),
      [(p, T.gives(lib, p)) for p in F.places(lib)])
for n, k in T.OLD_STARTERS.items():                       # DF1: his own folders, each given its type on Documents
    F.new_folder(lib, "", n); T.set_folder_type(lib, n, k)
check("... a folder he makes gives the type he sets for it", T.gives(lib, "Drafts") == "draft" and T.gives(lib, "To redline") == "redline"
      and T.gives(lib, "Forms and files to submit") == "submit" and T.gives(lib, "Reference") == "reference")

# ------------------------------------------------------------------ a file that comes in takes its folder's type
docx(os.path.join(root, "Drafts", "Heron Volume I.docx"), ["1.0 Approach", "Our relay crew operates the northern stations."])
pdf(os.path.join(root, "To redline", "Heron teaming agreement.pdf"), ["Teaming agreement", "The parties agree to bid together."])
pdf(os.path.join(root, "Forms and files to submit", "Heron rep and certs.pdf"), ["Representations", "The offeror certifies."])
pdf(os.path.join(root, "Reference", "Relay handbook.pdf"), ["Handbook", "Thermal cycling of relay hardware."])
pdf(os.path.join(root, "06_Cost and Pricing", "Heron rates.pdf"), ["Rates", "Labor rates by year."])
w.watch_now()
check("files put into the effort's folders are added by themselves", wait(lambda: not pg.running() and pg.lib is not None and len(pg.lib.all) == 5),
      (w.last_came_in, pg.lib and len(pg.lib.all)))
lib = pg.lib


def doc(name):
    return next((d for d in pg.lib.all if d["name"].lower().startswith(name.lower())), None)


def row(d):
    return next((r for r in range(t.rowCount()) if t.item(r, 0) and t.item(r, 0).data(Qt.UserRole) == d["id"]
                 and not t.item(r, 0).data(__import__("skqt.dochub", fromlist=["x"]).VERSION)), -1)


def types(name):
    return T.of(pg.lib, doc(name))


check("... each took its folder's type", types("Heron Volume I") == ["draft"] and types("Heron teaming") == ["redline"]
      and types("Heron rep") == ["submit"] and types("Relay handbook") == ["reference"],
      [(d["name"], T.of(lib, d)) for d in lib.all])
check("... and a file in a folder with no type has no type (4.234.0, N3)", types("Heron rates") == [], types("Heron rates"))
import effortrec as RR, docreturn as DR
rec = RR.Record(w.ws.root)
check("... the file to submit and the one to redline have their deliverables, as when a person ticks the type",
      DR.tile_of(rec, doc("Heron rep")["id"], "submit") is not None and DR.tile_of(rec, doc("Heron teaming")["id"], "redline") is not None)

# ------------------------------------------------------------------ the row
heads = [t.horizontalHeaderItem(c).text() for c in range(t.columnCount())]
check("the columns: Type is the document's type, the customer's kind of document is Kind, Used by is last",
      heads == ["Document", "Kind", "Source", "Version", "Type", "Status", "Used by"] and "Purpose" not in heads, heads)
rv, rt, rr = row(doc("Heron Volume I")), row(doc("Heron teaming")), row(doc("Relay handbook"))
check("a row's Type cell says the type in words (never color alone)", t.item(rv, 4).text() == "Draft" and t.item(rt, 4).text() == "To redline"
      and t.item(rr, 4).text() == "Reference", [t.item(r, 4).text() for r in range(t.rowCount())])
check("... and is drawn as a tag", isinstance(t.itemDelegateForColumn(4), DTY.Tags) and t.item(rv, 4).data(DTY.KEYS) == ["draft"])
pm = t.viewport().grab(t.visualItemRect(t.item(rt, 4))).toImage()
tone = D.color(T.TONES["redline"] + "_soft")
check("... the tag is filled in its type's color", any(pm.pixelColor(x, pm.height() // 2) == tone for x in range(pm.width())),
      pm.pixelColor(12, pm.height() // 2).name())
check("Used by names the tool that reads the file; Reference has none", t.item(rv, 6).text() == "Acronyms, Drafts"
      and t.item(rt, 6).text() == "Redlining" and t.item(rr, 6).text() == "" and t.item(rt, 6).font().underline()
      and "No tool" in t.item(rr, 6).toolTip(), [t.item(r, 6).text() for r in range(t.rowCount())])
DTY.clicked(pg, rt, 6, anywhere=True); app.processEvents()
check("a click on Used by opens that tool", w.current_key() == "redline" if hasattr(w, "current_key") else w.stack.currentWidget() is w.redline_page)
w.go("library"); app.processEvents()
um = DTY.used(pg, row(doc("Heron Volume I")), run=False)
check("... a type read by two tools offers the two", um is not None and [a.text() for a in um.actions()] == ["Open Acronyms", "Open Drafts"])

# ------------------------------------------------------------------ the tag's menu
DTY.set_type(pg, "reference", [doc("Heron rates")["id"]]); app.processEvents()   # 4.234.0 (N3): it came in with no type
m = DTY.tag_menu(pg, row(doc("Heron rates")), run=False)
acts = {a.text(): a for a in m.actions() if a.text()}
check("a click on the tag lists the eight types, the document's ticked", list(acts) == [n for _k, n in T.TYPES]
      and [n for n, a in acts.items() if a.isChecked()] == ["Reference"], [(n, a.isChecked()) for n, a in acts.items()])
check("... Draft is for a Word file of your own, and says so on a PDF", not acts["Draft"].isEnabled() and "Word file" in acts["Draft"].toolTip())
acts["Effort outline"].trigger(); app.processEvents()
d = doc("Heron rates")
check("ticking Effort outline: the row says so, Outline is its tool, and the document keeps a new key", T.of(pg.lib, d) == ["outline"]
      and d.get("outline") is True and t.item(row(d), 4).text() == "Effort outline" and t.item(row(d), 6).text() == "Outline", (T.of(pg.lib, d), d.get("outline")))
m = DTY.tag_menu(pg, row(d), run=False); acts = {a.text(): a for a in m.actions() if a.text()}
check("... Reference waits while the document has another type, and says why", not acts["Reference"].isEnabled() and "Untick" in acts["Reference"].toolTip())
acts["Effort template"].trigger(); app.processEvents()
check("a document may carry two types", T.of(pg.lib, doc("Heron rates")) == ["outline", "template"]
      and t.item(row(doc("Heron rates")), 4).text() == "Effort outline, Effort template" and t.item(row(doc("Heron rates")), 6).text() == "Outline, Setup")
DTY.set_type(pg, "outline", [d["id"]]); DTY.set_type(pg, "template", [d["id"]]); app.processEvents()
check("unticking both: Reference again, and the keys are gone from the file", T.of(pg.lib, doc("Heron rates")) == ["reference"]
      and "outline" not in doc("Heron rates") and "template" not in doc("Heron rates"))
n = DTY.set_type(pg, "customer", [d["id"]]); app.processEvents()
check("Customer document takes Reference's place: Shred reads it", n == 1 and T.of(pg.lib, doc("Heron rates")) == ["customer"]
      and pg.lib.role_of(doc("Heron rates")) == "matrix" and t.item(row(doc("Heron rates")), 6).text() == "Shred")
DTY.set_type(pg, "customer", [d["id"]]); app.processEvents()
check("unticking a document's only type leaves No type, said on the row", T.of(pg.lib, doc("Heron rates")) == []
      and t.item(row(doc("Heron rates")), 4).text() == "No type" and "no tool reads" in t.item(row(doc("Heron rates")), 4).toolTip())
DTY.set_type(pg, "reference", [d["id"]]); app.processEvents()
dv = doc("Heron Volume I")
DTY.set_type(pg, "draft", [dv["id"]]); app.processEvents()
off = not doc("Heron Volume I").get("draft")
DTY.set_type(pg, "draft", [dv["id"]], volume="*whole"); app.processEvents()   # 4.193.0 (DV2): Draft of is answered
check("Draft is the saved word it was (draft): unticked, then ticked again", off and doc("Heron Volume I").get("draft") is True
      and __import__("draftvols").can_mark(pg.lib, doc("Heron Volume I")))
dt = doc("Heron teaming")
DTY.set_type(pg, "redline", [dt["id"]], answer=True); app.processEvents()
check("unticking To redline takes its deliverable away, and leaves No type (4.234.0, N3)", T.of(pg.lib, doc("Heron teaming")) == []
      and DR.tile_of(RR.Record(w.ws.root), dt["id"], "redline") is None, T.of(pg.lib, doc("Heron teaming")))
DTY.set_type(pg, "redline", [dt["id"]], deliverable="new"); app.processEvents()
check("... and ticking it makes one", T.of(pg.lib, doc("Heron teaming")) == ["redline"] and DR.tile_of(RR.Record(w.ws.root), dt["id"], "redline") is not None)

# ------------------------------------------------------------------ the right-click repeats the tag
pg.select(dt["id"]); app.processEvents()
rm = DS.row_menu(pg, run=False)
top = [a.text() for a in rm.actions() if a.text()]
sub = next(a.menu() for a in rm.actions() if a.text() == "Type")
check("the right-click has Type, with the same eight; Purpose and Read as a draft are gone", "Type" in top and "Purpose" not in top
      and "Read as a draft" not in top and [a.text() for a in sub.actions() if a.text()][:8] == [n for _k, n in T.TYPES], top)
check("... and under them the Used by link, for the keyboard", [a.text() for a in sub.actions() if a.text()][8:] == ["Open Redlining"])
from PySide6.QtGui import QCursor
QCursor.setPos(t.viewport().mapToGlobal(t.visualItemRect(t.item(row(dt), 4)).topRight()) - __import__("PySide6.QtCore", fromlist=["QPoint"]).QPoint(3, -3))
check("a click beside the tag only selects the row", DTY.clicked(pg, row(dt), 4) is None)
check("... To redline is the word, here and where Redlining says it", [a.text() for a in sub.actions() if a.isChecked()] == ["To redline"]
      and __import__("docmarks").RETURN_NAMES["redline"] == "To redline")

# ------------------------------------------------------------------ Show
cb = pg.type_f
shows = [cb.itemText(i) for i in range(cb.count()) if cb.itemText(i)]
check("Show: Every type, the eight types, then whose", shows == ["Every type"] + [n for _k, n in T.TYPES] + ["From the customer", "Internal"], shows)


def listed():
    return sorted(t.item(r, 0).text().split("   ")[0] for r in range(t.rowCount()) if t.item(r, 0) and t.item(r, 0).data(Qt.UserRole))


cb.setCurrentIndex(cb.findData("type:redline")); app.processEvents()
one = listed()
cb.setCurrentIndex(cb.findData("type:reference")); app.processEvents()
refs = listed()
cb.setCurrentIndex(cb.findData("type:outline")); app.processEvents()
none = listed()
cb.setCurrentIndex(0); app.processEvents()
check("Show lists one type's documents; Every type brings them all back", one == ["Heron teaming agreement"] and refs == ["Heron rates", "Relay handbook"]
      and none == [] and len(listed()) == 5, (one, refs, none, listed()))
check("the row is still five things and no More", len(pg.bar.commands) <= 5 and not pg.bar.b_more.isVisibleTo(w))

# ------------------------------------------------------------------ a folder's type
node = DT.find(pg, "p:06_Cost and Pricing")
fm = DT.folder_menu(pg, node, run=False)
files = next(a.menu() for a in fm.actions() if a.text() == "Files here are...")
fa = {a.text(): a for a in files.actions() if a.text()}
check("a folder's right-click has Files here are..., with No type and the eight; a folder of his own starts with none",
      list(fa) == ["No type"] + [n for _k, n in T.TYPES] and [n for n, a in fa.items() if a.isChecked()] == ["No type"], [(n, a.isChecked()) for n, a in fa.items()])
check("... Trash and Made by the app have no such menu", DT.folder_menu(pg, DT.find(pg, DT.TRASH), run=False) is None)
fa["File to submit"].trigger(); app.processEvents()
check("setting it: the folder gives File to submit, and its tooltip says so", T.gives(pg.lib, "06_Cost and Pricing") == "submit"
      and "A file put here is: File to submit" in DT.find(pg, "p:06_Cost and Pricing").toolTip(0), DT.find(pg, "p:06_Cost and Pricing").toolTip(0))
check("... the files already there keep their types", T.of(pg.lib, doc("Heron rates")) == ["reference"])
pdf(os.path.join(root, "06_Cost and Pricing", "Heron price sheet.pdf"), ["Price sheet", "Prices by line item."])
w.watch_now()
check("... and a file that comes into it later takes it", wait(lambda: not pg.running() and doc("Heron price sheet") is not None)
      and T.of(pg.lib, doc("Heron price sheet")) == ["submit"], doc("Heron price sheet") and T.of(pg.lib, doc("Heron price sheet")))
check("a folder inside takes the type of the folder above until it has its own", F.new_folder(pg.lib, "06_Cost and Pricing", "Backup") is not None
      and T.gives(pg.lib, "06_Cost and Pricing/Backup") == "submit" and T.set_folder_type(pg.lib, "06_Cost and Pricing/Backup", "")
      and T.gives(pg.lib, "06_Cost and Pricing/Backup") == "")
dh = doc("Relay handbook")
n = F.move(pg.lib, dh["id"], "To redline"); pg.refresh(); app.processEvents()
check("moving a file never changes its type by itself", F.place_of(pg.lib, doc("Relay handbook")) == "To redline"
      and T.of(pg.lib, doc("Relay handbook")) == ["reference"], (F.place_of(pg.lib, doc("Relay handbook")), T.of(pg.lib, doc("Relay handbook"))))
to = F.rename(pg.lib, "06_Cost and Pricing", "06_pricing"); pg.refresh(); app.processEvents()
check("a renamed folder keeps the type it gives, and so does the folder inside", to == "06_pricing" and T.gives(pg.lib, "06_pricing") == "submit"
      and T.folder_type(pg.lib, "06_pricing/Backup") == "" and "06_Cost and Pricing" not in (pg.lib.extra.get("folder_types") or {}),
      (to, pg.lib.extra.get("folder_types")))
to = F.rename(pg.lib, "Reference", "Background"); pg.refresh(); app.processEvents()
check("... a starter folder too, under its new name", to == "Background" and T.gives(pg.lib, "Background") == "reference", pg.lib.extra.get("folder_types"))
check("an empty folder that is deleted takes what was set for it along", F.delete(pg.lib, "06_pricing/Backup")
      and "06_pricing/Backup" not in (pg.lib.extra.get("folder_types") or {}), pg.lib.extra.get("folder_types"))

# ------------------------------------------------------------------ the saved file
saved = json.load(open(pg.lib.index_path, encoding="utf-8"))
keys = set().union(*(set(d) for d in saved["docs"]))
check("the saved documents file keeps its format number; the folder types are kept beside the documents", saved.get("v") == __import__("docversions").INDEX_FORMAT == 4   # DF1: 4
      and isinstance(saved.get("folder_types"), dict) and saved["folder_types"].get("06_pricing") == "submit", (saved.get("v"), saved.get("folder_types")))
check("... a document's saved words are the ones it had (role, returns, draft); no new word for a type", "type_keys" not in keys and "types" not in keys
      and {"role"} <= keys and any(d.get("draft") for d in saved["docs"]) and any(d.get("returns") == ["redline"] for d in saved["docs"]), sorted(keys))
import docversions as DV
again = DV.Library(pg.lib.folder).load()
check("... and read again, each document has the same types", [T.of(again, d) for d in again.all] == [T.of(pg.lib, d) for d in pg.lib.all])
src = open(os.path.join(os.path.dirname(HERE), "typemarks.py"), encoding="utf-8").read() + open(os.path.join(os.path.dirname(HERE), "skqt", "typetags.py"), encoding="utf-8").read()
check("rules only: no network and no model in the type code", not any(x in src for x in ("import socket", "urllib", "requests", "http.client")))
w.close()
n = sum(checks)
print(f"\n{n}/{len(checks)} checks passed")
sys.exit(0 if n == len(checks) else 1)
