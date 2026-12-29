"""3.94.0 offscreen: the Styles page (Team > Standards > Styles). Empty: one way in. Bring in from a document: only
styles, New and Different shown and ticked, yours and the file's side by side, a set each. One row per style with its
versions as tabs; a set's view, the newer-version notice and Move this set; a style made here; Make a copy to change;
the row's menu. Fictional files (the Kestrel set)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
import stylelib as SL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 980); w.show()
w.go("styles"); app.processEvents()
sp = w.styles_page
check("Styles is a tab of Standards", ("styles", "Styles") in dict(__import__("skqt.mainwin", fromlist=["x"]).RAIL)["Template"])   # 4.28.0: a menu entry of Templates
check("empty: one way in", sp.empty.isVisible() and not sp.rows.isVisible())
check("4.364.0 (I6): Add... is in the bar at the top; Bring in is in the middle of the empty page only; the page's own bar has no main button",
      w.std_bar.b_add.isVisibleTo(w) and not w.std_bar.b_bring.isVisibleTo(w) and w.std_bar.b_bring.text() == "Bring in from a Word file..."
      and sp.bar.main is None and len(sp.bar.commands) <= 5)
DOC = os.path.join(A.BASE_DIR, "test_samples", "Kestrel_Technical_Volume.docx")
rfp = sp.new_set(name="RFP volume")
check("a new set shows on the left with its count", sp.sets.count() == 2 and "RFP volume" in sp.sets.item(1).text())
dlg = sp.bring_in(DOC, run=False)
shown = [r["name"] for r in dlg.shown]
# 4.98.0 (FS2; decision 91; rewritten at Nicholas's word of 2026-12-01 10:56): only the styles the document uses start ticked
used = [r for r in dlg.rows if r["group"] == "used"]
check("only styles, all new; the ones the document uses are ticked, the rest are not", dlg.rows and all(r["state"] == "new" for r in dlg.rows)
      and used and all(r["keep"] == (r["group"] == "used") for r in dlg.rows) and dlg.count() == len(used), (len(used), dlg.count()))
dlg.tick_all(False); app.processEvents()
check("a group's tick unticks every style of the open groups", dlg.count() == 0 and not dlg.b_go.isEnabled())
for r in dlg.rows:
    r["keep"] = r["name"] in ("Heading 1", "Normal", "Heading 2")
    r["set"] = rfp["id"] if r["name"] != "Normal" else None
dlg.count()
check("the button says how many", dlg.b_go.text() == "Bring in 3 styles", dlg.b_go.text())
c = dlg.go(); app.processEvents()
check("they come in, into their set", c["new"] == 3 and len(sp.row_ids) == 3 and len(SL.get_set(sp.lib, rfp["id"])["items"]) == 2, c)
check("each row: a preview in the style's look", len(sp.rows.findChildren(__import__("PySide6.QtWidgets", fromlist=["x"]).QWidget, "stylePreview")) == 3)   # 4.28.1: a box
dlg2 = sp.bring_in(DOC, run=False)
same = [r["name"] for r in dlg2.rows if r["state"] == "same"]
# 4.98.0 (FS2): the chips are gone and the row says it; one the document uses is shown and ticked, so it can join a set, and
# Heading 2, which this document does not use, waits unticked under Word's built-in, closed
check("met again: the three kept are Identical to one you have; the two the document uses are shown and ticked", sorted(same) == ["Heading 1", "Heading 2", "Normal"]
      and all((r["name"] in [x["name"] for x in dlg2.shown] and r["keep"]) == (r["group"] == "used") for r in dlg2.rows if r["state"] == "same")
      and sorted(r["name"] for r in dlg2.rows if r["state"] == "same" and r["group"] == "used") == ["Heading 1", "Normal"]
      and all("Identical to one you have" in r["words"] for r in dlg2.rows if r["state"] == "same"), same)
check("... shown when asked, with yours beside the file's", len(dlg2.shown) == len(dlg2.rows) and dlg2.table.cellWidget(0, 2) is not None
      or any(dlg2.table.cellWidget(i, 2) is not None for i in range(dlg2.table.rowCount())))
dlg2.reject()
# a new version of Heading 1
h1 = next(i for i in sp.lib.items if i["name"] == "Heading 1")
sp.lib.save_version(h1["id"], dict(sp.lib.values(h1), size=18.0))      # as a library from before 4.35.0 holds one: a version no set took
sp.refresh(); app.processEvents()
check("a set left on an earlier version (from before 4.35.0): its Heading 1 and the later one are two rows", len(sp.row_ids) == 4 and h1["id"] in sp.row_ids)
check("... and no row carries a version switch", not any(sp.rows.itemWidget(sp.rows.item(i)).findChildren(QPushButton, "verTab") for i in range(sp.rows.count())))
# a set's view: the version it uses, and the newer one
sp.sets.setCurrentRow(1); app.processEvents()
check("a set's rows show the version it uses", sp.sid == rfp["id"] and h1["id"] in sp.row_ids and len(sp.row_ids) == 2)
check("... and say a newer version came in", sp.notice.isVisible() and "Heading 1: this set uses version 1; the latest is version 2." in sp.notice_lab.text() and sp.b_move.text() == "Use the latest", sp.notice_lab.text())
sp.move_newer(); app.processEvents()
h1v2 = sp.lib.latest(h1["id"])
check("Move this set to v2", h1v2["id"] in SL.get_set(sp.lib, rfp["id"])["items"] and not sp.notice.isVisible())
# a style made here, in the set shown
it = sp.new_style(name="SK Compliance Char", typ="character", look={"font": "Calibri", "size": 11, "color": "C00000", "bold": True,
                                                                   "hidden": True}, marks="Compliance language")
check("a style made here joins the set shown", it and it["id"] in SL.get_set(sp.lib, rfp["id"])["items"] and it["id"] in sp.row_ids)
new, _st = SL.change_style(sp.lib, it["id"], {"font": "Calibri", "size": 11, "color": "8B0000", "bold": True, "hidden": True})
SL.move(sp.lib, rfp["id"], it["id"], new["id"]); sp.fill_sets(); sp.fill_rows()
check("Make a copy to change: a new version, shown on the row; the first stays", new and new["version"] == 2
      and sp.lib.get(it["id"]) is not None and new["id"] in sp.row_ids or new["id"] in [r["shown"] for r in SL.rows(sp.lib, None)])
sp.select(h1v2["id"]); app.processEvents()
acts = [a.text() for a in sp.row_menu(run=False).actions()]
check("the row's menu: Add to set, Take out of this set, See or change (4.30.1), Duplicate, Name this version, Remove",
      all(x in acts for x in ("Add to set", "Take out of this set", "See or change...", "Duplicate...", "Name this version...",
                              "Remove from the library")), acts)
sp.label_version(h1v2["id"], "large")
check("Name this version shows under the style's name", "large" in __import__("styleown").source_words(sp.lib, sp.lib.get(h1v2["id"])))
check("a style in a set is not removed", sp.remove([h1v2["id"]]) == 0)
sp.sets.setCurrentRow(0); app.processEvents()
pl = sp.new_set(name="Page-limited RFP")
sp.add_to_set(pl["id"], [h1["id"]])
check("one style, two sets, different versions", h1["id"] in SL.get_set(sp.lib, pl["id"])["items"]
      and h1v2["id"] in SL.get_set(sp.lib, rfp["id"])["items"])
check("the set list takes drops", sp.sets.acceptDrops())
sp.find.setText("compliance"); app.processEvents()
check("find a style by name", len(sp.row_ids) == 1)
print(f"{sum(checks)}/{len(checks)} passed")
w.close()
sys.exit(0 if all(checks) else 1)
