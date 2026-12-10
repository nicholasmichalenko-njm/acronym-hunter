"""4.125.0 (AC5 of claude/stationkeeper-acronyms-direction.md), offscreen: on Drafts > Graphics, a graphic's file is
checked against the effort's acronym list before it is placed (right-click, Check it against the acronym list): the
terms not in the list and the meanings it spells out that are not the list's, kept with the effort and said in its
Acronyms column; and the Submission Check's line for each volume from its last Check the drafts: terms only in figures,
meanings that differ, figures that could not be read, never a pass without a check of that file. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import acrgraphic as AGR, acrchecks as AK, acrmore as AM, docversions as DV, effort as E, finalcheck as FC, workspace as W
from pptx import Presentation
from PySide6.QtWidgets import QApplication, QMessageBox
said = []
QMessageBox.information = staticmethod(lambda *a, **k: said.append(a[2] if len(a) > 2 else ""))
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
GP = os.path.join(ED, "ground_segment.pptx")
pr = Presentation(); sl = pr.slides.add_slide(pr.slide_layouts[5])
sl.shapes.title.text = "The Kestrel Downlink (KDL) feeds the KZQ and the KGS"
pr.save(GP)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
lib = DV.Library(ws.p("documents")).load()
dG, _v = lib.add(GP, [], doc_name="Ground segment", category="graphics")

# ---- the rules, with no window
r = AGR.check(GP, [("KDL", "Kestrel Data Link"), ("KGS", "Kestrel Ground Segment")])
check("a graphic's file against the list: its words read exactly", r["how"] == "exact" and r["terms"].get("KGS") == 1, r)
check("... a term not in the list", r["not_listed"] == ["KZQ"], r["not_listed"])
check("... a meaning it spells out that is not the list's", r["differ"] == [("KDL", "Kestrel Downlink", "Kestrel Data Link")], r["differ"])
check("... said in one line", AGR.said(r) == "Checked: 1 not in the list (KZQ); 1 meaning(s) differ (KDL)", AGR.said(r))

app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
w.go("acronyms"); app.processEvents()
s = w.acronym_page.session
AM.add_manual(s, "KDL", "Acronym", "Kestrel Data Link", "", ("results", "list"))
AM.add_manual(s, "KGS", "Acronym", "Kestrel Ground Segment", "", ("results", "list"))
w.go("graphics"); app.processEvents()
gp = w.graphics_page
gp.select("doc:" + dG["id"])
m = gp.menu(None)
check("right-click a graphic's file: Check it against the acronym list", "Check it against the acronym list" in [a.text() for a in m.actions()],
      [a.text() for a in m.actions()])
got = gp.check_list(); app.processEvents()
check("... checked, and the window names what to fix", got is not None and said and "KDL: it writes Kestrel Downlink; the list says Kestrel Data Link." in said[-1]
      and "Not in the list: KZQ" in said[-1], said)
check("... kept with the effort", AGR.kept(w.ws).get("ground_segment.pptx", {}).get("not_listed") == ["KZQ"])
gp.select("doc:" + dG["id"])
check("... and said in its Acronyms column", gp.current()["acros"] == AGR.said(got), gp.current()["acros"])

# ---- the Submission Check's line, from the volume's last Check the drafts
docx = os.path.join(tmp, "Tech.docx")
snap = AK.snapshot({"use": {"KDL": 1}, "first_at": {"KDL": {"para": 2, "head": "1.1"}}, "spelled_as": {"KDL": ["Kestrel Downlink"]},
                    "figures": {"use": {"KGS": 1}, "where": {"KGS": ["Figure 1-2 (G012)"]}, "unread": ["Figure 1-3"],
                                "info": {"Figure 1-2 (G012)": {"how": "exact", "hash": "a"}, "Figure 1-3": {"how": "unread", "hash": ""}}}}, docx)
ctx = {"acr_checks": {"Tech.docx": snap}, "acr_listed": {"KDL": "Kestrel Data Link", "KGS": "Kestrel Ground Segment"}}
ln = FC.acr_figure_lines(docx, ctx)[0]
check("Submission Check: terms only in figures and meanings that differ fail the line", ln["status"] == FC.FAIL
      and "1 term only in figures (KGS)" in ln["detail"] and "1 meaning differ (KDL)" in ln["detail"]
      and "1 figure could not be read (Figure 1-3)" in ln["detail"] and ln["open"] == "acrchanges", ln)
snap2 = AK.snapshot({"use": {"KDL": 1, "KGS": 1}, "first_at": {}, "figures": {"use": {"KGS": 1}, "where": {"KGS": ["Figure 1-2"]}}}, docx)
ln = FC.acr_figure_lines(docx, dict(ctx, acr_checks={"Tech.docx": snap2}))[0]
check("... every figure read, nothing only in a figure, no meaning differs: a pass", ln["status"] == FC.PASS, ln)
ln = FC.acr_figure_lines(docx, dict(ctx, acr_checks={}))[0]
check("... never a pass without a check of this file", ln["status"] == FC.HUMAN and ln["open"] == "acronyms", ln)   # 4.169.0: Read again is on Decide
check("... each line says where it is fixed", FC.OPENS.get("acrchanges") == "Acronyms > Changes" and FC.OPENS.get("draftacr") == "Acronyms > First use" and FC.OPENS.get("acronyms") == "Acronyms > Decide")
w.close()
n = sum(checks)
print(f"QT ACRGRAPHIC 4125 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
