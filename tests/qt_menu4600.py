"""4.60.0 offscreen (Nicholas 2026-11-23, Layout 1): the menu is Quick tools, the effort's pages with no numbers,
the Template pages, Template Sets, Settings; the same with and without an effort open. With nothing open an effort's page is one
sentence and one button. Calendar and Tasks are tabs of Overview; Matrix and Outline are apart; Deliverables holds
Redlining; Team defaults is on Settings. Quick tools pins Redline a document. A file the watch adds by itself is never
a version of another document because it is like it, and a redline copy Prepare made is not added. Fictional (Kestrel)."""
# 4.118.0: Graphics leaves the menu for the last tab of Drafts (M4), at the same card answer.
# 4.117.0: Authors leaves the menu for a tab of the Overview (M3), at the same card answer.
# 4.114.0: the menu's list gains Acronyms after Drafts (and Documents' right-click Make it a deliverable... after Open), at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
import json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docintake as DI, docversions as DV, effort as E, workspace as W, watch as WA, redlinecopy as RC
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, noeffort as NE, toolshome as TH, navrail as NR
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


MENU = ["Overview", "Documents", "Shred", "Acronyms", "Technical Editing", "Rules", "Graphics Review", "Drafts", "Redlining", "Submit",   # MP1: the pillars first
        "Styles", "Formatting", "Quick Parts", "Template Sets", "Global Lists", "Effort Activity", "Effort Backup", "Settings"]   # 4.61.0
tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); CD = os.path.join(ED, "Customer documents"); os.makedirs(CD)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST, customer_dir=CD)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
src = os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", "Section_L_print.pdf")
P = os.path.join(CD, "Kestrel_Section_L.pdf"); shutil.copy2(src, P)
lib0 = DV.Library(ws.p("documents")).load()
sents = DI.read(P)
lib0.add(P, sents, doc_name="Section L", role="matrix", initial="L", dtype="Section L")
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()


def menu():
    return [b.text().replace("&&", "&") for b in w.step_btns.values()]


def hidden():
    return [k for k, b in w.step_btns.items() if b.isHidden()]


check("the menu, in order", menu() == MENU, menu())
check("nothing is hidden with no effort open", w.ws is None and hidden() == [], hidden())
check("no entry carries a number", all(b.n is None and not b.circle.isVisibleTo(w) for b in w.step_btns.values()))
check("no heading says the effort's path", not any("PATH" in (h.text() if h is not None else "") for h in w.group_heads.values()))
check("the two headings (4.333.0): Template, and what every effort and program shares", [h.text() for h in w.group_heads.values() if h is not None] == ["TEMPLATE", "EVERY EFFORT AND PROGRAM"])
check("no Team, Calendar or Tasks entry", not {"team", "calendar", "tasks"} & set(w.step_btns))

w.go("assign"); app.processEvents()
pg = w.noeffort_page
check("Shred with no effort open: one sentence and one button, no tabs", w.stack.currentWidget() is pg and pg.say.text() == NE.SAY["assign"]
      and pg.btn.text() == "Open or create an effort" and w._tab_keys == [] and not w.stepper.isVisibleTo(w), w._tab_keys)
check("... the entry stays lit and the page is named", w.step_btns["assign"].isChecked() and w.page_title.text() == "Shred", w.page_title.text())
for k in NE.SAY:
    w.go(k); app.processEvents()
check("every effort page but Overview says so with nothing open", all(NE.wanted(w, k, menu=k in NE.FROM_MENU) for k in NE.SAY) and not NE.wanted(w, "home")
      and set(NE.SAY) == ({k for k, _t in MW.RAIL[0][1]} - {"home", "techedit", "rules"}) | {"styles", "prodstd", "designs"} | {"activity", "authors", "graphics", "stylesheet",
                                                                   "matrix", "outline", "setups", "finalcheck"})   # 4.229.0 (TE1): Style sheet; MP1: tabs now
pg.btn.click(); app.processEvents()
check("the button goes to the efforts", w.stack.currentWidget() is w.efforts_page)
w.go("styles"); app.processEvents()
check("a page of a set opened by a link needs no effort: the first Global set shows (4.333.0)", w.stack.currentWidget() is w.styles_page)

w.open_effort("Kestrel"); app.processEvents()
check("with an effort open: the same menu, nothing hidden", menu() == MENU and hidden() == [], hidden())
check("... and the Template heading has the effort's name", w.group_heads["Template"].text() == "KESTREL TEMPLATE")
w.go("assign"); app.processEvents()
check("Shred opens with an effort", w.stack.currentWidget() is not w.noeffort_page)
w.rail_go("home"); app.processEvents()
check("Schedule is a tab of Overview (4.326.0: it holds Calendar, Tasks and Meetings)", w._tab_keys == ["overview", "custinfo", "custqa", "schedule", "authors", "notes"], w._tab_keys)
w.go("calendar"); app.processEvents()
check("... and Calendar lights Overview", w.step_btns["home"].isChecked() and w.page_title.text() == "Overview", w.page_title.text())
w.go("matrix"); app.processEvents()
check("Matrix: Shred's tab (MP1; 4.115.0, M1: no tabs of its own)", w._tab_keys == ["assign", "matrix", "outline", "setups"] and w.page_title.text() == "Shred", w._tab_keys)   # 4.66.0: Assign first, Place under its More
w.go("outline"); app.processEvents()
check("Outline is Shred's tab (MP1; the marking is a button on it)", w.step_btns["assign"].isChecked() and w._tab_keys == ["assign", "matrix", "outline", "setups"] and w.page_title.text() == "Shred", (w._tab_keys, w.page_title.text()))
w.go("deliverables"); app.processEvents()
check("Deliverables is Submit's first tab (MP1)", w.step_btns["deliverables"].isChecked() and w._tab_keys == ["deliverables", "finalcheck", "postsub"], w._tab_keys)
w.go("redline"); app.processEvents()
check("Redlining is its own entry (4.61.0)", w.step_btns["redline"].isChecked() and w.stack.currentWidget() is w.redline_page and w._tab_keys == [], w._tab_keys)
for d in DV.Library(ws.p("documents")).load().all:
    DV.Library(ws.p("documents")).load().set_returns(d["id"], ["redline"])
    __import__("toollists").add(ws, "redline", [d["id"]])      # 4.235.0 (NR2): marked, then added on Redlining's list
w.go("redline"); app.processEvents()
check("a document marked: Check and Exceptions show", w._tab_keys == ["redline", "rcheck", "exceptions"], w._tab_keys)
w.go("settings"); app.processEvents()
sp = w.settings_page
check("Team defaults is on Settings", "team_card" in dict(sp.SECTIONS)["Global data and training"] and sp.MOVED == ())

# Quick tools
check("Quick tools pins Redline a document for every role", all("redline" in p for p in TH.ROLE_PINS.values())
      and TH.TOOLS["redline"][0] == "Make a Word file from a PDF" and TH.TOOLS["redline"][2] == "file")
pf = os.path.join(cfg, TH.PINS_FILE)
json.dump({"pins": ["acrfinder"]}, open(pf, "w"))
check("pins saved before 4.60.0 gain it once", TH.load_pins(cfg) == ["acrfinder", "redline", "markups"], TH.load_pins(cfg))
TH.save_pins(cfg, ["acrfinder"])
check("... and unpinning it stays", TH.load_pins(cfg) == ["acrfinder"], TH.load_pins(cfg))
made = []                                               # 4.106.0 (Nicholas 2026-12-02 23:09 MT, "In the work"): the tool works in the
w.redline_page.prepare = lambda r=None, path=None, **k: made.append((r, path)) or P     # effort open now; before, the file went to Prepare by its path
out = w.tools_page.open("redline", paths=[P])
libq = DV.Library(ws.p("documents")).load()
dq = next((d for d in libq.all for v in d["versions"] if v.get("sha256") == DV.sha256(P)), {})
check("Make a Word file from a PDF works in the open effort, with no question: its document's row goes to Prepare", out == "redline"
      and len(made) == 1 and made[0][1] is None and w.redline_page.rows[made[0][0]][0] == dq.get("id") and "redline" in libq.returns_of(dq)
      and w.effort_name == "Kestrel", (made, out, dq.get("id")))

# the watch: no version by likeness
lib = DV.Library(ws.p("documents")).load()
other = os.path.join(ED, "Kestrel Section L notes.docx")
open(other, "wb").write(b"not the same bytes")
like = lambda p: sents + [{"x": "One more line the customer added."}]          # noqa: E731
e1 = DI.plan(lib, [other], like)[0]
e2 = DI.plan(lib, [other], like, by_likeness=False)[0]
check("Add files shows a file like a document, the version left to his pick (4.234.0, call b)", e1["choice"] == "new" and e1["doc"] and e1["best"], e1["choice"])
check("a file the watch adds by itself is a document of its own", e2["choice"] == "new" and not e2["doc"], (e2["choice"], e2["doc"]))
copy = os.path.join(ED, RC.copy_name(P))
open(copy, "wb").write(b"a prepared copy")
check("a file merely named like a redline copy is still a file that came in", not WA._made_here(copy))
json.dump({"source": "Kestrel_Section_L.pdf"}, open(copy + RC.SIDE, "w"))
check("a redline copy Prepare made is not one", WA._made_here(copy))

print(f"MENU 4600 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
