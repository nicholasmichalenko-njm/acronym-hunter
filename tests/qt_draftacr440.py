"""4.4.0 Drafts > Acronyms (claude/stationkeeper-drafts-plan-4.4.md, step 3; decision 7), offscreen, on a two-volume
fictional effort: Check the drafts reads each volume's newest draft against the effort's acronym list; the counts per
volume; a term not in the list goes back to Acros & Abs marked From our drafts: <volume>, once; it shows here until it is
decided there; Fix in a copy opens the 3.92.0 check on the selected volume; In our drafts on Acros & Abs opens this tab.
Fictional content only."""
# 4.121.0 (AC1): checks rewritten for The list as Acronyms' own tab, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
# 4.112.0 (SM1): checks rewritten at Nicholas's word of 2026-12-04, on a card, "Rewrite them (Recommended)": Customer's acronyms is a Drafts tab.
# 4.114.0: checks rewritten for Acronyms as its own menu item (Head start, Our drafts) and Drafts opening on Status, at Nicholas's word of 2026-12-05 on a card, "Rewrite them (Recommended)".
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, docxw, draftvols as DV, acrmore as AM
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n"
                                                 "Volume II Management\n2.1 Management Plan")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()

def file_drafts():
    """4.174.0 (DH5; his card D2, 2026-12-10): the Word file in a volume's folder is not read; File as the next draft
    keeps it on Documents first, as the offer's button does."""
    import draftoffer as DO
    return DO.file_all(w.ws, getattr(w.review, "M", None))



def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
__import__("firstusestart").put_need(w.ws, 2)   # FT-A (4.232.0): this test holds a term used twice to first use, as before
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page)
M = w.review.M
vols = DV.volumes(M)
ap = w.acronym_page
w.go("acronyms"); app.processEvents()
s = ap.session
check("the effort's acronym session", s is not None)
AM.add_manual(s, "KPO", "Acronym", "Kestrel Program Office", "", ("results", "list"))
from skqt.acrlayout import list_entries
check("KPO is in the list", ("KPO", "Kestrel Program Office") in list_entries(s), list_entries(s))

F1, F2 = os.path.join(tmp, "lib1"), os.path.join(tmp, "lib2"); os.makedirs(F1); os.makedirs(F2)
d1 = docxw.Doc(); d1.heading(vols[0], 1); d1.heading("1.1 Technical Approach", 2)
d1.rich([("The KPO reviews each design. The Kestrel Program Office (KPO) leads the work. The ZQX bench runs nightly.", None)])
p1 = os.path.join(F1, "Tech.docx"); d1.save(p1)
d2 = docxw.Doc(); d2.heading(vols[1], 1); d2.heading("2.1 Management Plan", 2)
d2.rich([("The ZQX bench and the WVR log are kept weekly.", None)])
p2 = os.path.join(F2, "Mgmt.docx"); d2.save(p2)
DV.set_folder(w.ws, vols[0], F1); DV.set_folder(w.ws, vols[1], F2)

w.go("draftacr"); app.processEvents()             # 4.142.0 (TP1): In our drafts left Head start; Our drafts is a tab
pg = w.draftacr_page
check("4.169.0 (NT4): Acronyms > First use opens", w.stack.currentWidget() is pg and w._tab_keys == ["acronyms", "acrlist", "draftacr"], w._tab_keys)
check("one main button, Fix (4.197.0, FU4); each volume's draft is listed", pg.bar.main is pg.b_fix and pg.table.rowCount() == 2
      and not hasattr(pg, "b_check"))
file_drafts(); rows = pg.check(); app.processEvents()
n1, n2 = DV.acr_counts(rows[0]["report"]), DV.acr_counts(rows[1]["report"])
check("each volume checked against the list", n1["before"] == 1 and n1["unlisted"] == 1 and n2["unlisted"] == 2, (n1, n2))
check("... the first-use counts in the table (4.169.0: terms not in the list are counted on Decide, not here)",
      [pg.table.item(0, c).text() for c in (2, 3)] == ["1", "0"] and pg.table.columnCount() == 4,
      [[pg.table.item(i, c).text() for c in range(pg.table.columnCount())] for i in range(2)])
z = s.results.get("ZQX") or {}
check("a term not in the list goes back to Acronyms, marked From our drafts", z.get("from_drafts") == vols
      and [v for v in vols if any(str(x).startswith(f"From our drafts: {v} | ") for x in z.get("locations") or [])] == vols
      and "WVR" in s.results, z)                         # 4.187.7: kept at its places in each volume's draft
check("... kept with the session", "ZQX" in (w.ws.load_session() or {}).get("manual_items", {}))
from skqt import acrdecidetab as DT
w.go("acronyms"); app.processEvents()
ap.showing_box.setCurrentIndex(ap.showing_box.findData(DT.OURS)); ap.tabs.setCurrentIndex(1); app.processEvents()
shown = [ap.table.item(i, 0).text() for i in range(ap.table.rowCount())]
check("4.169.0 (NT1): ... shown on Decide until it is decided (Showing: our drafts)", DV.pending(s) == {"WVR": [vols[1]], "ZQX": vols}
      and shown == ["WVR", "ZQX"] and not hasattr(pg, "pending_list"), shown)
ap.showing_box.setCurrentIndex(0); w.go("draftacr"); app.processEvents()
check("... said in a sentence", "2 term(s) not in the list are on Decide" in pg.said.text(), pg.said.text())
file_drafts(); pg.check()
check("checking again adds nothing twice; the count says what is listed (WF5)", len([t for t in s.results if t == "ZQX"]) == 1
      and "2 term(s) not in the list are on Decide" in pg.said.text(), pg.said.text())
# 4.169.0 (NT1): a term from our drafts is decided on Decide like any other find (the list of them on this tab is gone)
check("4.233.0 (FT4): First use's bar is five commands with no More (4.250.0, AM5: Accept and Deny)", pg.bar.labels() == ["Accept", "Deny",
      "Accept all of this kind", "Next first use", "Export copy with first-use changes"] and not pg.bar.more_menu.actions(), pg.bar.labels())
s.add(["WVR"], "Wide View Radiometer"); app.processEvents()
check("Added on Decide: in the list with its meaning, no longer waiting", s.effort.rows["WVR"]["Status"] == "In the list"
      and s.effort.rows["WVR"]["Definition"] == "Wide View Radiometer" and sorted(DV.pending(s)) == ["ZQX"], s.effort.rows.get("WVR"))
s.set_status(["ZQX"], "Not a term"); app.processEvents()
check("Not a term: decided, nothing from our drafts is left", s.effort.rows["ZQX"]["Status"] == "Not a term" and DV.pending(s) == {}, DV.pending(s))
check("it is the same decision on Acronyms", ap.session is s and s.results["WVR"].get("effort") == "In the list")
pg.table.selectRow(0)
dlg = pg.fix(); app.processEvents()
check("4.169.0 (NT4): the picked volume's first-use findings are on the tab, under the drafts", dlg is pg.review and os.path.basename(dlg.path) == os.path.basename(p1) and dlg.path == pg.rows[0]["file"]   # 4.174.0 (DH5): the draft on Documents
      and dlg.isVisibleTo(w) and any(f["term"] == "KPO" and f["kind"] == "before" for f in dlg.report["findings"]))
w.close()
n = sum(checks)
print(f"QT DRAFTACR 440 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
