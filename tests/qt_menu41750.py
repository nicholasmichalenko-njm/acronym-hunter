"""4.175.0 offscreen (RA1 of claude/stationkeeper-the-record-and-the-app-direction.md, section 5a; Nicholas's words of
2026-12-10 16:07 MT: Documents "underneath Overview and separate", no "the customers ask" and "our response" text, no
Global Standards item "if managing those is doable from the styles quickparts, page layout, etc."; his card answer of
16:45 MT, "Its own menu entry, Formatting"). The Effort group has no labels: Overview, Documents, a thin line, then the
tools. 4.333.0 (TS-2): Template reads Styles, Formatting, Quick Parts; Template Sets and Global Lists are for every effort.
Global Standards is no entry: its old key opens Styles with the Global Standards in view. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E
import effortset as ES
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, navrail as NR
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()

effort = [t for _k, t in MW.RAIL[0][1]]
check("the Effort group: Overview, Documents, then the tools (MP1: the pillars, a line, the rest)", effort == ["Overview", "Documents", "Shred", "Acronyms",
                                                                      "Technical Editing", "Rules", "Graphics Review", "Drafts", "Redlining", "Submit"], effort)
lay = w.step_btns["home"].parentWidget().layout()
pos = {lay.itemAt(i).widget(): i for i in range(lay.count()) if lay.itemAt(i).widget() is not None}
said = [x.text() for x in pos if isinstance(x, QLabel)]
check("no label says The customer's ask or Our response", not any(t in ("The customer's ask", "Our response") for t in said)
      and not hasattr(NR, "HALVES"), said)
line = getattr(w, "menu_line", None)
check("a thin line with no words (MP1: above Drafts, under Technical Editing)",
      line is not None and not isinstance(line, QLabel) and line.height() <= 2
      and pos[w.step_btns["graphicsreview"]] + 1 == pos[line] == pos[w.step_btns["drafts"]] - 1)
check("... Overview and Documents are above it, next to each other", pos[w.step_btns["home"]] + 1 == pos[w.step_btns["library"]])
check("... it shows with nothing open", not line.isHidden())

std = list(dict(MW.RAIL)["Template"])   # 4.229.0: Technical Editing comes before it
check("the Template group in the direction's order; Template Sets beside Global Lists (4.333.0)",
      std == [("styles", "Styles"), ("prodstd", "Formatting"), ("designs", "Quick Parts")]
      and dict(MW.RAIL)["Every Effort and Program"] == [("tplsets", "Template Sets"), ("refs", "Global Lists")], std)
check("Global Standards is no entry in the menu", "globalstd" not in w.step_btns
      and all(t != "Global Standards" for _g, items in MW.RAIL for _k, t in items))
check("Settings is as it was", [t for _k, t in MW.RAIL[-1][1]] == ["Effort Activity", "Effort Backup", "Settings"])
check("the group headings (4.333.0)",
      [h.text() for h in w.group_heads.values() if h is not None] == ["TEMPLATE", "EVERY EFFORT AND PROGRAM"])

w.go("prodstd"); app.processEvents()
check("with nothing open Formatting opens on the first Global set, under Template Sets (4.333.0)", w.page_title.text() == "Efforts" and w.step_btns["tplsets"].isChecked()
      and w.page_crumb.text() == "Template Sets", (w.page_title.text(), w.page_crumb.text()))
check("... with nothing open it opens (no effort is needed)", w.stack.currentWidget() is w.prodstd_page)

w.open_effort("Kestrel"); app.processEvents()
w.go("home"); app.processEvents()
check("with an effort open the standards are the effort's own until asked", not ES.viewing_global())
ok = w.go("globalstd"); app.processEvents()
check("the old Global Standards key opens Template Sets (4.333.0)",
      ok is not False and w.stack.currentWidget() is w.tplsets_page and w.step_btns["tplsets"].isChecked())
from skqt import setplace as SP
SP.open_set(w, "", "styles"); app.processEvents()
check("a Global set opens on the page asked for", ES.viewing_global() and w.stack.currentWidget() is w.styles_page)
w.go("formatstd"); app.processEvents()
check("... it stays in view on the next standards page", ES.viewing_global() and w.stack.currentWidget() is w.formatstd_page)
w.go("home"); app.processEvents()
check("... and leaves view on any other page", not ES.viewing_global())
check("the line above Drafts still shows with an effort open", not line.isHidden())

from skqt import programsview as PV
saved = PV.is_open
PV.is_open = lambda _w: True                      # a program open: Documents and the effort's steps go, and so does the line
w.refresh_access(); app.processEvents()
after = [b for b in w.group_items[NR.RAIL_HEAD] if pos[b] > pos[line]]
check("the line goes when Documents or everything under it is hidden",
      line.isHidden() == (w.step_btns["library"].isHidden() or all(b.isHidden() for b in after)))
PV.is_open = saved
w.refresh_access(); app.processEvents()
check("... and is back with the effort", not line.isHidden())
w.close()
print(f"QT MENU 41750 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
