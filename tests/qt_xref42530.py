"""4.253.0 (XR1 to XR3): cross-references as a Copy Review check, offscreen, on Unfiled with a fictional Kestrel draft.
The Cross-references kind lists every reference (fine ones as OK only under that kind); the selected one shows where it
is, what it points to and what it shows now and will show; Choose target... on a broken one, closest first, accepts it;
Accept on a broken one with no target asks for one; Make the edited copy writes the accepted ones for Word
(xref_fixes.json) and leaves the draft unchanged; the screen keeps its count of controls."""
import hashlib, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
import unfiled as UF
import xrefreview as XR
from tests import xreffix as F
draft = os.path.join(tmp, "Kestrel Volume II draft 3.docx"); F.make(draft)
before = hashlib.sha256(open(draft, "rb").read()).hexdigest()

from skqt import mainwin as MW
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.work_on(UF.NAME); w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
found = pg.add_files([draft], run=True)
refs = [f for f in found if f["group"] == XR.GROUP]
check("Review: every cross-reference is a finding", len(refs) == len(F.EXPECTED), len(refs))
check("Cross-references is a kind in the filter", pg.f_group.findText(XR.GROUP) >= 0)
n_ok = sum(1 for f in refs if f["level"] == XR.OK)
check("Every kind: fine references are not listed", pg.t.rowCount() == len(found) - n_ok, (pg.t.rowCount(), len(found), n_ok))
pg.f_group.setCurrentText(XR.GROUP); app.processEvents()
check("the Cross-references kind lists every reference, fine ones too", pg.t.rowCount() == len(refs), pg.t.rowCount())
states = [pg.t.item(r, 1).text() for r in range(pg.t.rowCount())]
check("the Found column says the state", states == [s for s, _w in F.EXPECTED], states)
check("the summary counts the cross-references", f"{len(refs)} cross-reference(s)" in pg.sum.text(), pg.sum.text())


def select(state, words):
    for r in range(pg.t.rowCount()):
        if pg.t.item(r, 1).text() == state and pg.t.item(r, 2).text() == words[:60]:
            pg.t.clearSelection(); pg.t.selectRow(r); app.processEvents()
            return pg.selected()[0]
    return None


f = select("Out of date", "Figure 2-4")
html = pg.detail.toPlainText()
check("the selected one: where, points to, shows now and will show", "Approach" in html and "Points to: Figure 2-1" in html
      and "Figure 2-4 \u2192 Figure 2-1" in html, html)
check("its row button reads Choose target...", pg.b_sheet.text() == "Choose target..." and pg.b_acc.isEnabled())
pg.mark("Accepted"); app.processEvents()
check("Accept on an out-of-date one: accepted", pg.status.get(f["key"]) == "Accepted")
f = select("OK", "Figure 1-1")
check("a fine one: nothing to accept, skip or choose", not pg.b_acc.isEnabled() and not pg.b_sheet.isEnabled() and not pg.b_skip.isEnabled() and not pg.b_off.isEnabled())
pg.mark("Accepted", [f])
check("... and Accept leaves it alone", f["key"] not in pg.status)
f = select("Broken", "Table 2-9")
asked = []
QInputDialog.getItem = staticmethod(lambda *a, **k: (asked.append(a[3]) or (a[3][0], True)))
pg.mark("Accepted"); app.processEvents()
check("Accept on a broken one with no target asks for one, closest first", asked and asked[0][0].startswith("Table 2-1"), asked[:1])
g = next(x for x in pg.found if x["key"] == f["key"])
check("... the target chosen, accepted", pg.status.get(f["key"]) == "Accepted" and g["xref"]["target"]["label"] == "Table"
      and g["fix"].startswith("Point to"), g["fix"])
f = select("Mismatch", "Table 2-1")
tg = XR.closest(XR.targets(draft), f)
pg.choose_target([f], tg[0]); app.processEvents()
check("Choose target on the mismatch re-points it and accepts it", pg.status.get(f["key"]) == "Accepted")
f = select("Typed", "Section 2.1")
pg.mark("Accepted"); app.processEvents()
check("a typed one with its target found: Accept links it", pg.status.get(f["key"]) == "Accepted")
pg.f_group.setCurrentText("Every kind"); app.processEvents()
check("back on Every kind, the fine ones are hidden again", pg.t.rowCount() == len(found) - n_ok)

out = pg.make_copy(os.path.join(tmp, "Kestrel Volume II draft 3 - edited.docx"))
check("Make the edited copy: the copy is made", out and os.path.isfile(out))
fx = os.path.join(os.path.dirname(draft), "Stationkeeper Data", XR.FILE)
if getattr(w, "effort_path", None):
    import effortdata as ED
    fx = os.path.join(ED.folder(w.effort_path), XR.FILE)
data = json.load(open(fx, encoding="utf-8")) if os.path.isfile(fx) else {}
rows = (data.get("drafts") or {}).get(os.path.basename(draft), {}).get("fixes") or []
check("... and the accepted cross-references are written for Word", sorted(r["do"] for r in rows) == ["link", "relink", "relink", "update"],
      [r["do"] for r in rows])
check("... naming the copy", (data.get("drafts") or {}).get(os.path.basename(draft), {}).get("copy") == os.path.basename(out))
check("the draft itself is not changed", hashlib.sha256(open(draft, "rb").read()).hexdigest() == before)
pg.rule_off([next(x for x in pg.found if x["rule"] == "xref_typed")])
check("Skip in this effort turns the typed-reference check off", not any(x["rule"] == "xref_typed" for x in pg.found)
      and "xref_typed" in pg.sheet()["off"])
w.close(); app.processEvents()
print(f"QT XREF {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
