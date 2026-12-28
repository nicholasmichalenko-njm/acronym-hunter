"""4.175.0 offscreen (RA1 of claude/stationkeeper-the-record-and-the-app-direction.md, sections 5b to 5e; Nicholas's
card answers of 2026-12-10: "A switch on each standards page", "A line on every standards page", "Three buttons, same
on every page", "Refuse it, and the app lists misses"). Every standards page has one bar at its top: the switch Global
Standards | This effort that names the workbook a change goes to, the version line that opens who has it, Add...,
Bring in from a Word file... and Open in Excel where the page does each, and how many cells of the workbook the app
could not use. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E
import effortset as ES, globalfolder as GF, globalstd as GS, teamlib as T
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, globalview as GV, partadd as PA, stdbar as SB
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
bar = w.std_bar
vis = lambda b: b.isVisibleTo(w)

# ------------------------------------------------------------------ no effort open
w.go("home"); app.processEvents()
check("no bar on a page that is not a standards page", not vis(bar))
w.go("styles"); app.processEvents()
check("Styles has the bar at its top", vis(bar) and bar.step == "styles")
check("with no effort open the first Global set shows, with its three pages as tabs and the way to every set (4.333.0)", vis(bar.b_all)
      and [b.text() for b in bar.tabs.values() if vis(b)] == ["Styles", "Formatting", "Quick Parts"] and bar.tabs["styles"].isChecked() and not vis(bar.b_from))
check("... and the bar names the workbook a change goes to", "Global Standards.xlsx" in bar.where.text() and "and to everyone" in bar.where.text(),
      bar.where.text())
check("the three buttons, in the same words on every page", (SB.ADD, SB.BRING, SB.EXCEL) == ("Add...", "Bring in from a Word file...", "Open in Excel")
      and [b.text() for b in (bar.b_add, bar.b_bring, bar.b_excel)] == ["Add...", "Bring in from a Word file...", "Open in Excel"])
want = {"styles": (1, 0, 1), "prodstd": (0, 1, 1), "formatstd": (1, 1, 0), "designs": (1, 0, 0), "templates": (0, 0, 0),   # 4.364.0 (I6): an empty page's middle has it
        "rules": (1, 0, 0), "refs": (0, 0, 0)}
got = {}
for step in want:
    w.go(step); app.processEvents()
    got[step] = (int(vis(bar.b_add)), int(vis(bar.b_bring)), int(vis(bar.b_excel))) if vis(bar) else None
check("each standards page shows the buttons it can do (Open in Excel only where its rows are in the workbook today)", got == want, got)
check("the page's own bars no longer repeat them", not hasattr(w.styles_page, "b_bring") and not hasattr(w.styles_page, "b_new")
      and "Open the Global Standards workbook" not in w.styles_page.bar.labels() and not hasattr(w.named_page, "b_new")
      and w.formatstd_page.import_btn.isHidden() and w.designs_page.bar.main is None)
check("with no version yet the line says so", bar.b_version.text().startswith("Global: this PC"), bar.b_version.text())

# ------------------------------------------------------------------ an effort open: its own set, and the way to the Global one
w.open_effort("Kestrel"); app.processEvents()
w.go("styles"); app.processEvents()
check("with an effort open a standards page is the effort's own, with no tabs of a Global set", vis(bar.b_from) and not vis(bar.b_all) and not vis(bar.tabs["styles"])
      and bar.side() == "effort" and not ES.viewing_global())
check("... and names the effort's workbook", "Kestrel_Effort_Standards.xlsx" in bar.where.text() and "everyone" not in bar.where.text(),
      bar.where.text())
calls = []
real = w.styles_page.refresh
w.styles_page.refresh = lambda: (calls.append(ES.viewing_global()), real())[1]
bar.b_from.click(); app.processEvents()
check("the Global set it starts from opens from the bar and the page reads again", ES.viewing_global() and bar.side() == "shared"
      and vis(bar.b_all) and not vis(bar.b_from) and calls == [True], calls)
check("... the bar names the Global Standards workbook", "Global Standards.xlsx" in bar.where.text(), bar.where.text())
w.go("formatstd"); app.processEvents()
check("the set stays in view on its Page Layout, part of Formatting", ES.viewing_global() and bar.step == "formatstd" and bar.tabs["prodstd"].isChecked() and vis(bar.b_back))
w.go("refs"); app.processEvents()
check("Words and Terms is one for everyone: no set's tabs and no effort there", vis(bar) and not vis(bar.b_from) and not vis(bar.b_all) and bar.side() == "shared")
w.go("rules"); app.processEvents()
if bar.side() == "shared":
    bar.b_rules.click(); app.processEvents()
check("Rules goes back to the effort's own from its bar", not ES.viewing_global() and bar.side() == "effort"
      and bar.b_rules.text() == "Rules for Every Effort and Program")
bar.pick("shared"); app.processEvents()
w.go("home"); app.processEvents()
check("leaving the standards pages puts the effort's own back in view", not ES.viewing_global() and not vis(bar))
w.go("styles"); app.processEvents()
check("... so the next standards page is the effort's own again", bar.side() == "effort" and vis(bar.b_from))
w.styles_page.refresh = real

# ------------------------------------------------------------------ a save to the Global Standards is still shared at once
F = os.path.join(tmp, "Shared", "Global Standards"); os.makedirs(F)
GV.link(w.settings_page, F)
w.go("styles"); app.processEvents()
bar.pick("shared"); app.processEvents()
GV.share_now(w)
n0 = GS.state(cfg)["version"]
with ES.as_global():
    w.styles_page.lib.fresh()
it = w.styles_page.add("Kestrel Callout")
check("Add... on Styles makes a style with none selected", it is not None and it["name"] == "Kestrel Callout")
w.go("home"); app.processEvents()
check("a change saved in the Global Standards is shared when the person leaves them, with no button", GS.state(cfg)["version"] == n0 + 1
      and GF.versions(F)[-1] == n0 + 1, (n0, GS.state(cfg)["version"], GF.versions(F)))
w.go("styles"); app.processEvents()
line = bar.b_version.text()
check("the version line: the number, and how many people are on it", line.startswith(f"Global version {n0 + 1}.") and "1 of 1 person is on it." in line, line)
d = bar.open_version(run=False)
check("the line opens who has it: the list, no buttons to other pages, Use it now when one is ready",
      d.page.edit_card.isHidden() and not d.page.who_card.isHidden() and d.page.who.rowCount() == 1 and hasattr(d.page, "gs_use"))
check("... the shared folder's setup stays in Settings", hasattr(w.settings_page, "gsl_card") and not hasattr(d.page, "gs_link"))

# ------------------------------------------------------------------ Add... on each page
bar.pick("shared"); app.processEvents()
sp = w.styles_page
sp.refresh(); sp.select(it["id"]); app.processEvents()
cp = sp.add("Kestrel Callout Blue")
check("Add... with a style selected makes a copy under the new name, with its values", cp is not None and cp["id"] != it["id"]
      and cp["name"] == "Kestrel Callout Blue" and (sp.lib.values(cp) or {}).get("type") == (sp.lib.values(it) or {}).get("type"))
w.go("formatstd"); app.processEvents()
fp = w.formatstd_page
n = len(fp.lib.items)
src = fp.current()
new = bar.actions["add"].__self__.add_item("Kestrel page") if src is not None else None
check("Add... on Page Layout: a copy of the selected item to change, kept as a Draft", src is not None and new is not None and new["id"] != src["id"]
      and new["name"] == "Kestrel page" and new["status"] == "draft" and len(fp.lib.items) == n + 1
      and fp.lib.values(new) == fp.lib.values(src) and fp.current()["id"] == new["id"], (src and src["name"], new and new["name"]))
again = fp.add_item("Kestrel page")
check("... a name already taken gets a number", again is not None and again["name"] == "Kestrel page (2)", again and again["name"])
w.go("templates"); app.processEvents()
check("Add... on Templates is New template (its window's job)", bar.actions.get("add") == w.named_page.new)
w.go("rules"); app.processEvents()
got = bar.act("add")
check("Add... on Rules goes to the line a rule is typed on", got is w.rules_page.new_text)

# ------------------------------------------------------------------ Add... on Quick Parts: a blank Word file, kept when saved
w.go("designs"); app.processEvents()
dp = w.designs_page
opened, brought = [], []
dp.bring_in = lambda path=None, run=True: (brought.append(path), None)[1]
st = PA.start(dp, opener=opened.append)
path = st["path"]
check("Add... on Quick Parts makes a blank Word file and opens it in Word", opened == [path] and os.path.isfile(path)
      and path.endswith(".docx") and open(path, "rb").read(2) == b"PK" and st["timer"].isActive())
check("... while Word has not taken it yet the app waits", PA.look(dp, run=False) == "waiting" and not brought)
lock = os.path.join(os.path.dirname(path), "~$" + os.path.basename(path)[2:]); open(lock, "w").close()
check("... while Word holds it nothing happens", PA.look(dp, run=False) == "editing" and not brought and os.path.isfile(path))
check("... a second Add... says one is already open", PA.start(dp, opener=opened.append) is st and len(opened) == 1)
os.remove(lock); os.utime(path, (time.time() + 5, time.time() + 5))
check("... saved and closed: what it holds is offered the way Bring in offers it", PA.look(dp, run=False) == "saved" and brought == [path]
      and not st["timer"].isActive())
st2 = PA.start(dp, opener=opened.append)
p2 = st2["path"]
lock = os.path.join(os.path.dirname(p2), "~$" + os.path.basename(p2)[2:]); open(lock, "w").close()
PA.look(dp, run=False); os.remove(lock)
check("... closed with nothing saved: the file is taken away and nothing is added", PA.look(dp, run=False) == "unchanged"
      and not os.path.exists(p2) and brought == [path] and not st2["timer"].isActive())

# ------------------------------------------------------------------ Open in Excel, the cells not used, the person's own columns
w.go("styles"); app.processEvents()
bar.pick("shared"); app.processEvents()
book = bar.open_excel()
check("Open in Excel opens the Global Standards workbook (written first when it is not there yet)", book == T.book_path(cfg)
      and os.path.isfile(book) and os.path.basename(book) == "Global Standards.xlsx", book)
check("... its tip names the tab this page's rows are on", "Styles tab" in bar.b_excel.toolTip(), bar.b_excel.toolTip())
check("with every cell understood there is no notice", not vis(bar.b_refused) and not vis(bar.own))
st = T.state(cfg)
st["refused"] = [{"tab": "Styles", "row": 7, "column": "Size (pt)", "typed": "4000", "raw": 4000, "allowed": "a number from 1 to 1638",
                  "name": "Kestrel Callout", "volume": "", "set": ""},
                 {"tab": "Page setups", "row": 3, "column": "Orientation", "typed": "Sideways", "raw": "Sideways",
                  "allowed": "Portrait or Landscape", "name": "Letter", "volume": "", "set": ""}]
st["own_cols"] = {"Styles": ["Reviewed by", "Why", "Tab stops"], "Captions": ["Note"]}
T._save_state(cfg, st)
bar.fill(); app.processEvents()
check("the page says how many cells of its tab the app could not use", vis(bar.b_refused)
      and bar.b_refused.text() == "1 cell in the workbook could not be used", bar.b_refused.text())
check("... and how many columns of the person's own its tab holds (an agreed column is not one)", vis(bar.own)
      and bar.own.text() == "2 columns of your own", bar.own.text())
d = bar.open_refused(run=False)
row = [d.table.item(0, j).text() for j in range(5)]
check("the notice opens the list: tab, row, column, what was typed, what it accepts; this page's first",
      d.table.rowCount() == 2 and row == ["Styles", "7 (Kestrel Callout)", "Size (pt)", "4000", "a number from 1 to 1638"]
      and d.table.item(1, 0).text() == "Page setups", row)
w.go("prodstd"); app.processEvents()
check("Formatting lists its own tabs' cell", vis(bar.b_refused) and bar.b_refused.text() == "1 cell in the workbook could not be used"
      and bar.own.text() == "1 column of your own", (bar.b_refused.text(), bar.own.text()))
bar.pick("effort"); app.processEvents()
check("on the effort's own page the notice is the effort workbook's own (none here)", bar.side() == "effort" and not vis(bar.b_refused))
book = bar.open_excel()
check("... and Open in Excel opens the effort's workbook", os.path.basename(book or "") == "Kestrel_Effort_Standards.xlsx" and os.path.isfile(book), book)

# ------------------------------------------------------------------ one effort's formatting keeps its own band
w.go("effortfmt"); app.processEvents()
check("the effort's Formatting page has the bar, on the effort's side (4.305.0)", vis(bar) and bar.side() == "effort" and vis(bar.b_from) and vis(bar.b_layout))
w.prodstd_page.edit_effort(); app.processEvents()
check("the full editor on one effort's formatting keeps its amber band and has no bar", w.stack.currentWidget() is w.prodstd_page
      and w.prodstd_page.mode == "effort" and not vis(bar) and not w.prodstd_page.band.isHidden())
w.go("prodstd"); app.processEvents()
check("the page itself has the bar and no band", vis(bar) and w.prodstd_page.band.isHidden())
w.close()
print(f"QT STDBAR 41750 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
