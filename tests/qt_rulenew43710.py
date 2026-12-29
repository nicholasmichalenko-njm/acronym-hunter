"""4.371.0 (D90, D92), offscreen: a rule changed for every effort waits on an open effort's Rules page, in a view of its own,
until it is taken; the page says so and never that every effort reads it; and in a small window every box that can be ticked
stays in sight. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E, effortset as ES, ruleset as RS, rulefacets as F, slideset as SL, rulebook as RB
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt.rulecells import COL_APPLIES, COL_FROM, COL_MUST, COL_SLIDES, COL_VALUE, SUB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config"); os.makedirs(cfg); EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1450, 880); w.show()
SAID = []
real = w.status; w.status = lambda t, *a, **k: (SAID.append(t), real(t, *a, **k))[1]
w.open_effort("Kestrel"); app.processEvents(); w.go("rules"); app.processEvents()
v = w.rules_page.view
views = lambda: [v.views.tabData(i) for i in range(v.views.count())]
v.set_scope("effort"); app.processEvents()
check("nothing waits: no view for it, no button", F.NEWER not in views() and not v.b_new.isVisible() and not v.b_new_all.isVisible())
was = RS.get(cfg, "long_sentence", w.ws)["value"]

v.set_scope("standards"); app.processEvents()
v.select("long_sentence"); v.use_value("30")
check("a value changed for every effort: the words are true", "already started keeps its own" in SAID[-1] and "Every effort reads" not in SAID[-1], SAID[-1])
v.select("passive"); v.set_slides(False)
check("... and for Slides", "Rules page" in SAID[-1], SAID[-1])
rid = w.rules_page.new_text.setText("Every figure is called out first.") or w.rules_page.add_own()

v.set_scope("effort"); app.processEvents()
i = views().index(F.NEWER) if F.NEWER in views() else -1
check("the effort's page has a view with the count", i >= 0 and v.views.tabText(i).casefold() == "changed in global  3", [v.views.tabText(j) for j in range(v.views.count())])
check("the value in use is still the effort's", RS.get(cfg, "long_sentence", w.ws)["value"] == was)
total = len([r for r in v.every if not r.get("lacking")])
check("a rule it lacks is not counted in All rules", F.view_counts(v.every)[F.ALL] == total and len(v.rows) == total)
v.views.setCurrentIndex(i); app.processEvents()
check("the view lists the three", {r["id"] for r in v.rows} == {"long_sentence", "passive", f"new:R{rid}"}, [r["id"] for r in v.rows])
v.select("long_sentence"); app.processEvents()
check("under the value: what Global has", v.t.item(v.row_of("long_sentence"), COL_VALUE).data(SUB) == "Global: 30")
check("the panel says it, with a button for it and one for all", "30" in v.p_new.text() and v.b_new.isVisible() and v.b_new_all.isVisible() and "3" in v.b_new_all.text(), v.p_new.text())
v.select(f"new:R{rid}"); app.processEvents()
check("a rule it lacks can only be added", v.b_new.text().casefold() == "add this rule" and not v.opt_buttons and not v.on_buttons and v.t.item(v.row_of(f"new:R{rid}"), COL_VALUE).text() == "Not in this effort")
v.b_new.click(); app.processEvents()
check("... one press adds it", any(r["text"].startswith("Every figure") for r in RB.load(cfg)["own"]) and "1 rule taken" in SAID[-1], SAID[-1])
v.select("long_sentence"); v.b_new.click(); app.processEvents()
check("one press: the effort reads the Global value, not marked as its own", RS.get(cfg, "long_sentence", w.ws)["value"] == 30 and not RS.get(cfg, "long_sentence", w.ws)["set"])
check("one left: no button for all", v.select("passive") and v.b_new.isVisible() and not v.b_new_all.isVisible())
v.b_new.click(); app.processEvents()
check("all taken: the view is gone and every rule shows", F.NEWER not in views() and len(v.rows) == len(v.every) and SL.of(cfg, "passive", w.ws) is False)
v.set_scope("standards"); app.processEvents(); v.select("doubled"); v.switch(False); v.select("wordy"); v.switch(False)
v.set_scope("effort"); app.processEvents(); v.select("wordy"); v.b_new_all.click(); app.processEvents()
check("Take All takes them all", not v.newer and not RS.get(cfg, "doubled", w.ws)["on"] and not RS.get(cfg, "wordy", w.ws)["on"])

# D92: the columns, in the two sizes the faults were found at
for size, hidden in (((1450, 880), set()), ((1024, 700), {COL_APPLIES})):
    w.resize(*size); app.processEvents(); app.processEvents()
    t = v.t
    right = {c: t.columnViewportPosition(c) + t.columnWidth(c) for c in (COL_VALUE, COL_SLIDES, COL_MUST)}
    check(f"{size[0]} by {size[1]}: Slides and Required are in sight", all(x <= t.viewport().width() for x in right.values()) and not any(t.isColumnHidden(c) for c in right), (right, t.viewport().width()))
    check("... the rest as the width allows", {c for c in (COL_FROM, COL_APPLIES) if t.isColumnHidden(c)} == hidden, t.viewport().width())
    h = t.horizontalHeader()
    check("... and Required is not cut", t.columnWidth(COL_MUST) >= h.fontMetrics().horizontalAdvance("Required") + 8, t.columnWidth(COL_MUST))
# found on the PC: a button that goes away once pressed gave its place to the next control, and the page went to its foot
from PySide6.QtWidgets import QScrollArea
def above(x):
    got = []
    while x is not None:
        got += [x] if isinstance(x, QScrollArea) else []
        x = x.parentWidget()
    return got
v.set_scope("standards"); app.processEvents(); v.select("doubled"); v.switch(True); v.select("wordy"); v.switch(True)
v.set_scope("effort"); app.processEvents()
w.resize(1024, 700); w.activateWindow(); app.processEvents(); app.processEvents()
for name, rule, press in (("Use the Global Rule", "doubled", lambda: v.b_new), ("Take All", "wordy", lambda: v.b_new_all if v.b_new_all.isVisible() else v.b_new)):
    v.select(rule); app.processEvents()
    bars = [a.verticalScrollBar() for a in above(v)]
    for x in bars:
        x.setValue(0)
    press().setFocus(); at = app.focusWidget() is press(); press().click(); app.processEvents(); app.processEvents()
    check(f"{name}: the list stays in sight and has the keys", at and [x.value() for x in bars] == [0] * len(bars) and app.focusWidget() is v.t, (at, [(x.value(), x.maximum()) for x in bars], app.focusWidget()))
# 4.372.0 (D96): ticking a rule's Slides box scrolled the list, and left the rule mostly out of sight in a small window
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
v.set_scope("standards"); v.clear_show(); app.processEvents()
place = lambda rid: v.t.visualItemRect(v.t.item(v.row_of(rid), COL_SLIDES))
for part in (0.0, 0.4, 1.0):
    sb = v.t.verticalScrollBar(); sb.setValue(int(sb.maximum() * part)); app.processEvents()
    seen = [r["id"] for r in v.rows if r.get("slides") is not None and v.t.viewport().rect().contains(place(r["id"]))]
    for rid in seen[:1] + seen[-1:]:
        y = place(rid).top()
        QTest.mouseClick(v.t.viewport(), Qt.LeftButton, Qt.NoModifier, place(rid).center()); app.processEvents(); app.processEvents()
        r, top = place(rid), v.t.viewport().mapTo(w, v.t.viewport().rect().topLeft()).y()
        check(f"Slides ticked in a small window: {rid} stays where it was", r.top() == y and v.t.viewport().rect().contains(r), (y, r, v.t.viewport().height(), top, [x.verticalScrollBar().value() for x in above(v)]))
w.resize(1500, 950); app.processEvents()
print("TEST_OK" if all(checks) else "TEST_FAILED", f"{sum(checks)}/{len(checks)}", flush=True)
import hangguard
hangguard.end(0 if all(checks) else 1)
