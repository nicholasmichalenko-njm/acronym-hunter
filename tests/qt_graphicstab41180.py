"""4.118.0 offscreen (M4 of claude/stationkeeper-effort-menu-direction.md; Nicholas "Agreed", 2026-12-05 00:13 MT; and
open item B28): Graphics is off the left-hand menu and is the Graphics tab of Drafts, listing the needs from Shred and
the graphic ideas authors wrote in their packets, each under its section; the Outline's section panel counts them.
B28: a requirement's "?" card leads with who the piece is about; a Customer info fact's card says where it usually is
only from a hint that names a form block or a section. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import assignlinks as AL, effort as E, workspace as W, setupdoc as SD
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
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
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk\n1.3 Schedule")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
import effortrec as RR, graphics as GX, storyboard as SB, graphiclog as GL, shredcards as SC
effort = [k for k, _t in MW.RAIL[1][1]]
check("Graphics is not a menu entry", "graphics" not in effort and "graphics" not in w.step_btns, effort)
check("... it is the last tab of Drafts", [k for k, _t in MW.TABS["drafts"]][-1] == "graphics" and MW.HEAD_OF["graphics"] == "drafts")
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
M = w.review.M
labs = SD.labels(M)
sec = labs[1]
rec = RR.Record(w.ws.root)
GX.add(rec, "Site map", section=sec)
SB.save(rec, sec, graphics="A timeline of the transition\n\nAn org chart")
w.go("graphics"); app.processEvents()
gp = w.graphics_page
check("go('graphics') opens the Graphics tab, under Drafts", w.stack.currentWidget() is gp and w.step_btns["drafts"].isChecked()
      and "graphics" in w._tab_keys and w.page_tabs.tabText(w._tab_keys.index("graphics")) == "Graphics", w._tab_keys)
names = {g["name"]: g for g in gp.every}
check("the tab lists the need from Shred and each author's idea, under its section",
      {"Site map", "A timeline of the transition", "An org chart"} <= set(names) and names["An org chart"]["where"] == sec
      and names["An org chart"]["type"] == "From the author packet", sorted(names))
check("an idea is a need: the Needs filter keeps it", any(r["name"] == "An org chart" for r in GL.shown(gp.every, "need")))
check("per section: the needs and the ideas", GL.per_section(rec).get(sec) == 3)
check("the Outline's line for the section", GL.section_line(w, sec) == "3 graphics (Drafts > Graphics)" and GL.section_line(w, labs[0]) == "")
check("B28 (1): the requirements' cards lead with who the piece is about",
      all(SC.lines(k)[0][0] == SC.WHO for k in ("instruction", "evaluation", "requirement")))
check("B28 (2): a fact whose hint does not say where takes the Effort detail line",
      all(SC.fact_card(l)[SC.WHERE] == SC._EFFORT_DETAIL_WHERE for l in ("Customer", "NAICS", "Solicitation type", "Security clearance")))
check("... and a hint naming a form block or a section is kept", SC.fact_card("Buying office")[SC.WHERE].startswith("Issued by: SF 33 block 7")
      and SC.fact_card("Period of performance")[SC.WHERE] == "Section F.")
w.close()
print(f"QT GRAPHICS TAB 41180 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
