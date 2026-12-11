"""SF16 (4.167.4): every earlier decision holds in the next draft. Based on 4.4.0 Drafts > Acronyms (claude/stationkeeper-drafts-plan-4.4.md, step 3; decision 7), offscreen, on a two-volume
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


# his decisions, made before any draft
for t in ("ZQX", "TLMX-8", "QQS", "QQ", "BRVX"):
    AM.add_manual(s, t, "Acronym", "", "", ("results",))
s.add(["QQ"], "Quiet Quarter")
s.set_status(["ZQX"], "Not a term")
s.set_form("TLMX-8", "TLMX"); s.add(["TLMX"], "Test Line")
s.set_plural("QQS", "QQ")
s.set_status(["BRVX"], "Not a term")
import draftcarry as DC
of = DC.how(s)
check("each decision is named in his words", of("ZQX") == "Not a term" and of("TLMX-8") == "Kept as TLMX"
      and of("QQS") == "Plural of QQ" and of("NWTX") == "", (of("ZQX"), of("TLMX-8"), of("QQS")))

F1 = os.path.join(tmp, "lib1"); os.makedirs(F1)
TEXT = "The Kestrel Program Office (KPO) leads. The ZQX bench, the TLMX-8 line, the QQS and the NWTX log. BRVX too."
d1 = docxw.Doc(); d1.heading(vols[0], 1); d1.heading("1.1 Technical Approach", 2); d1.rich([(TEXT, None)])
d1.save(os.path.join(F1, "Tech_v1.docx"))
DV.set_folder(w.ws, vols[0], F1)
w.go("draftacr"); app.processEvents()
pg = w.draftacr_page
file_drafts(); rows = pg.check(); app.processEvents()
r0 = [r for r in rows if r["volume"] == vols[0]][0]
unl = sorted(f["term"] for f in r0["report"]["findings"] if f["kind"] == "unlisted")
check("first draft: only the new term is not in the list", unl == ["NWTX"], unl)
check("... and only it is below to decide", sorted(DV.pending(s)) == ["NWTX"], sorted(DV.pending(s)))
check("... the check says which earlier decisions held", "held for 3 term(s)" in pg.said.text() and "ZQX (Not a term)" in pg.said.text()
      and "QQS (Plural of QQ)" in pg.said.text() and "TLMX-8" not in unl, pg.said.text())
s.set_status(["NWTX"], "Not a term"); app.processEvents()   # 4.169.0: decided on Decide

time.sleep(1.1)
d2 = docxw.Doc(); d2.heading(vols[0], 1); d2.heading("1.1 Technical Approach", 2); d2.rich([(TEXT + " The ZQX bench again.", None)])
d2.save(os.path.join(F1, "Tech_v2.docx"))
file_drafts(); rows = pg.check(); app.processEvents()
r0 = [r for r in rows if r["volume"] == vols[0]][0]
check("the next draft is the one checked", r0["file"].endswith("Tech_v2.docx"), r0["file"])
unl = [f["term"] for f in r0["report"]["findings"] if f["kind"] == "unlisted"]
check("next draft: nothing to decide again, the new term's Not a term held too", unl == [] and DV.pending(s) == {}, (unl, DV.pending(s)))
check("... and the check names all four", "held for 4 term(s)" in pg.said.text() and "NWTX (Not a term)" in pg.said.text(), pg.said.text())
fig = {"findings": [], "figures": {"unlisted": [{"term": "ZQX", "where": "In Figure 1 (read from the picture)"},
                                                {"term": "FRESH", "where": "In Figure 1"}]}}
got = DC.apply(s, fig)
check("a figure's finds follow the same decisions", got == {"ZQX": "Not a term"} and [u["term"] for u in fig["figures"]["unlisted"]] == ["FRESH"], got)

w.close(); app.processEvents()
print(f"QT DRAFTCARRY 41674 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
