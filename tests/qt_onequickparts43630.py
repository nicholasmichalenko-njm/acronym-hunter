"""4.363.0 (pick B1, LU-4) offscreen: one Quick Parts page. What the second page held is on the first: the numbered
categories (a list beside Find, on the Quick Parts' own tabs), and on a row's right-click Every Value..., Pages It
Fills..., Effort Types... and Status. An old link to the second page opens Quick Parts. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import libcats as LC, templatelib as TL
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
from _qpfixture import with_glossary

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
gl = os.path.join(tmp, "Kestrel Master.dotx")
with_glossary(os.path.join(HERE, "pefix", "data", "PE_Master_Effort_Template.dotx"), gl, table_hdr=True)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
check("there is one page of Quick Parts", not hasattr(w, "qpstd_page") and "qpstd" not in w.pages)
w.go("designs"); app.processEvents()
pp = w.designs_page
pp.bring_in(gl, run=False).go(); app.processEvents()


def tab(kind):
    pp.tabs.setCurrentIndex(next(i for i in range(pp.tabs.count()) if pp.tabs.tabData(i) == kind)); app.processEvents()


tab("covers")
check("covers have no category list", not pp.cat.isVisible())
ok = w.go("qpstd"); app.processEvents()
check("an old link to the second page opens Quick Parts, on its Quick Parts tab", ok is not False and w.stack.currentWidget() is pp and pp.kind == "quick")
every = [i for k in ("tables", "callouts", "hf", "quick") for i in (tab(k) or list(pp.row_ids))]
have = {pp.lib.menu_of(pp.lib.get(i[2:]))[0] for i in every}
check("every Quick Part of the library is on one of its tabs", len(every) == len({i.get("family") or i["id"] for i in pp.lib.items if i["kind"] == "quickpart"}) > 2, every)
best = max(("tables", "callouts", "hf", "quick"), key=lambda k: (tab(k), len(pp.row_ids))[1])
tab(best); n_all = len(pp.row_ids); one = pp.row_ids[0]
check("a Quick Part's tab lists the numbered categories, with how many", pp.cat.isVisible() and pp.cat.itemText(0) == "Every category" and pp.cat.count() >= 2,
      [pp.cat.itemText(i) for i in range(pp.cat.count())])
from skqt import partrow, partvalues
partrow.word_menu(pp, one, "09 Kestrel moved", "docParts"); app.processEvents()
i = pp.cat.findData("09 Kestrel moved")
check("a part's category is changed on its Word menu line, and the list has it", i > 0 and pp.cat.itemText(i) == "09 Kestrel moved (1)", i)
pp.cat.setCurrentIndex(i); app.processEvents()
check("a category shows its own parts only", pp.row_ids == [one], pp.row_ids)
pp.cat.setCurrentIndex(0); app.processEvents()
check("... and Every category shows them all again", len(pp.row_ids) == n_all)

pp.rows.clearSelection(); pp.select(one); pp.rows.currentItem().setSelected(True)
labels = [a.text() for a in pp.row_menu(run=False).actions()]
check("a row's right-click has what the second page had", {"Every Value...", "Pages It Fills...", "Effort Types...", "Status"} <= set(labels)
      and not any(t.startswith("Details") for t in labels), labels)
check("Pages It Fills... keeps the number typed", partvalues.pages(pp, [one[2:]], 3) and TL.Library(cfg).get(one[2:])["pages"] == 3)


def words():
    return " | ".join(x.text() for x in pp.rows.itemWidget(pp.rows.item(pp.row_ids.index(one))).findChildren(QLabel))


check("... and the row says it", "fills 3 pages (typed)" in words(), words())
partvalues.status(pp, [one[2:]], "retired")
check("Status is kept, and the row says a retired part is", LC.status(TL.Library(cfg).get(one[2:])) == "retired" and "Retired" in words(), words())
partvalues.status(pp, [one[2:]], "approved")
T = partvalues.types_after
check("several parts: a box left filled keeps each part's own types; an answered one goes to all", T(["a"], {LC.ALL: False, "a": None, "b": True}) == ["a", "b"]
      and T(["c"], {LC.ALL: False, "a": None, "b": True, "c": False}) == ["b"] and T([LC.ALL], {LC.ALL: None, "a": False}) == [LC.ALL] and T(["a"], {LC.ALL: True}) == [LC.ALL])
qs = [i["id"] for i in pp.lib.items if i["kind"] == "quickpart"][:2]
was, real, calls = [LC.effort_types(pp.lib.get(q)) for q in qs], LC.set_effort_types, []


def second_fails(lib, ids, ets):
    calls.append(ids)
    if len(calls) == 2:
        raise OSError("disk full")
    return real(lib, ids, ets)


LC.set_effort_types = second_fails
try:
    partvalues.answer_types(pp.lib, qs, {LC.ALL: False, "zz": True}); failed = False
except OSError:
    failed = True
LC.set_effort_types = real
check("several parts: when one can't be saved, none is changed", len(qs) == 2 and failed
      and [LC.effort_types(pp.lib.get(q)) for q in qs] == was == [LC.effort_types(TL.Library(cfg).get(q)) for q in qs])
index = os.path.join(pp.lib.root, "index.json.tmp")
os.makedirs(index)                                     # the index itself can't be written
try:
    partvalues.answer_types(pp.lib, qs, {LC.ALL: False, "zz": True}); failed = False
except OSError:
    failed = True
os.rmdir(index)
check("... nor when the library itself can't be saved, here or in the file", failed
      and [LC.effort_types(pp.lib.get(q)) for q in qs] == was == [LC.effort_types(TL.Library(cfg).get(q)) for q in qs])
check("Effort Types... tags it", partvalues.effort_types(pp, [one[2:]], [LC.ALL]) == 1 and LC.effort_types(TL.Library(cfg).get(one[2:])) == [LC.ALL])

d = partvalues.window(pp, one[2:], run=False)
check("Every Value... lists every value, with nothing to save yet", d.editor.tree_ed.topLevelItemCount() > 2 and not d.b_save.isEnabled() and not d.b_new.isEnabled())
vals = dict(pp.lib.values(pp.lib.get(one[2:]))); vals["as_built"] = not vals.get("as_built")
d.edited(vals)
check("a changed value can be saved, or kept as a new version", d.b_save.isEnabled() and d.b_new.isEnabled())
d.save(); app.processEvents()
check("Save keeps it in this version", TL.Library(cfg).values(TL.Library(cfg).get(one[2:]))["as_built"] == vals["as_built"])
d = partvalues.window(pp, one[2:], run=False)
v2 = dict(vals); v2["as_built"] = not vals["as_built"]; v2["note_kestrel"] = "x"; d.edited(v2)
new = d.save_version("tight"); app.processEvents()
check("Save as a New Version keeps the one before", new is not None and int(new["version"]) == 2 and pp.cur == "q:" + new["id"]
      and TL.Library(cfg).values(TL.Library(cfg).get(one[2:]))["as_built"] == vals["as_built"], new)
gid = pp.lib.add("quickpart", "Kestrel Gone", dict(vals, note_kestrel="gone"))[0]["id"]
d = partvalues.window(pp, gid, run=False); d.edited(dict(vals, note_kestrel="typed")); d.show()
pp.lib.items[:] = [i for i in pp.lib.items if i["id"] != gid]        # taken out while its window was open
said, was_status = [], w.status
w.status = lambda t, *a, **k: said.append(t)
try:
    kept = d.save() is False and d.save_version("late") is None
except Exception as e:
    kept = repr(e)
w.status = was_status
check("a part taken out meanwhile: neither button says Saved, and the window keeps what was typed", kept is True and d.isVisible()
      and len(said) == 2 and all("Nothing was saved" in t for t in said), (kept, said))
d.reject()
pp.find.setText("no such part"); app.processEvents()
check("an empty result says so where the eye is", pp.nothing.isVisible() and pp.nothing.text(), pp.nothing.text())
pp.find.setText(""); app.processEvents()
check("... and goes when there are rows", not pp.nothing.isVisible())
w.close()
n = sum(checks)
print(f"ONE QUICK PARTS PAGE QT 4.363.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
