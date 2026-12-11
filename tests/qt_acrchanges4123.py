"""4.123.0 (AC3 of claude/stationkeeper-acronyms-direction.md), offscreen, on a fictional effort: each Check the drafts is
kept per volume (acronym_checks.json); Acronyms > Changes compares a volume's newest check with the one before: New, Gone,
Meanings differ (the draft spells a term out two ways, or not as the list does), First use moved (another heading, or the
spelled-out use cut), Only in a figure now (a text box keeps a term the text dropped). One main button, Go to next change;
a term not in the list opens Our drafts, one in the list opens The list. Fictional content only."""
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


import acrchecks as AK
sys.path.insert(0, HERE)
F1 = os.path.join(tmp, "lib1"); os.makedirs(F1)
p1 = os.path.join(F1, "Tech.docx")
def draft(paras):
    d = docxw.Doc(); d.heading(vols[0], 1)
    for kind, text in paras:
        (d.heading(text, 2) if kind == "h" else d.rich([(text, None)]))
    d.save(p1)
draft([("h", "1.1 Technical Approach"), ("p", "The Kestrel Program Office (KPO) leads the work. The KPO meets weekly."),
       ("p", "The KGS links each site. The QRV bench runs nightly.")])
DV.set_folder(w.ws, vols[0], F1)
AM.add_manual(s, "KGS", "Acronym", "Kestrel Ground Segment", "", ("results", "list"))
pg = w.draftacr_page
w.go("draftacr"); app.processEvents(); file_drafts(); pg.check(); app.processEvents()
h = AK.history(w.ws, vols[0])
check("each check is kept with the effort, per volume", len(h) == 1 and os.path.isfile(os.path.join(w.ws.root, AK.FILE))
      and h[0]["file"] == "Tech.docx" and h[0]["terms"]["KPO"]["text"] == 2, h)
w.go("acrchanges"); app.processEvents()
cp = w.acrchanges_page
check("4.169.0 (NT1): Acronyms: Decide, List, Changes, First use", w._tab_keys == ["acronyms", "acrlist", "acrchanges", "draftacr"]
      and w.stack.currentWidget() is cp, w._tab_keys)
check("one main button, Go to next change", cp.bar.main is cp.b_next)
check("a volume checked once: nothing to compare yet, said", cp.rows == [] and "nothing to compare yet" in cp.said.text(), cp.said.text())
# the next draft: KGS cut from the text but kept in a text box; QRV gone; ZNT new; KPO spelled out two ways and its first
# use under another heading
draft([("h", "1.2 Management"), ("p", "The KPO meets weekly. The Kestrel Project Office (KPO) signs off."),
       ("p", "The Kestrel Program Office (KPO) leads the work. The ZNT log is kept."), ("p", "BOXHERE")])
import re, zipfile
z = zipfile.ZipFile(p1); files = {n: z.read(n) for n in z.namelist()}; z.close()
box = ('<w:r><w:drawing xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
       'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">'
       '<wp:anchor><wp:docPr id="3" name="Text Box 3"/><a:graphic><a:graphicData><wps:wsp><wps:txbx><w:txbxContent><w:p><w:r>'
       '<w:t>KGS uplink</w:t></w:r></w:p></w:txbxContent></wps:txbx></wps:wsp></a:graphicData></a:graphic></wp:anchor></w:drawing></w:r>')
doc = re.sub(r"<w:r>(?:(?!<w:r>).)*?BOXHERE.*?</w:r>", box, files["word/document.xml"].decode(), count=1, flags=re.S)
files["word/document.xml"] = doc.encode()
with zipfile.ZipFile(p1, "w") as z:
    for n, data in files.items():
        z.writestr(n, data)
w.go("draftacr"); app.processEvents(); file_drafts(); pg.check(); w.go("acrchanges"); app.processEvents()
got = {(r["kind"], r["term"]) for r in cp.rows}
check("New: a term in this draft and not the last", (AK.NEW, "ZNT") in got, sorted(got))
check("Gone: in the last draft, nowhere in this one", (AK.GONE, "QRV") in got, sorted(got))
check("Meanings differ: spelled out two ways", any(r["kind"] == AK.DIFFER and r["term"] == "KPO" and "two ways" in r["said"] for r in cp.rows),
      [r for r in cp.rows if r["term"] == "KPO"])
check("First use moved: under another heading", any(r["kind"] == AK.MOVED and r["term"] == "KPO" and "1.2 Management" in r["said"] for r in cp.rows),
      [r for r in cp.rows if r["term"] == "KPO"])
check("Only in a figure now: the text dropped it, a text box keeps it", any(r["kind"] == AK.ONLY_FIG and r["term"] == "KGS" and "Text Box 3" in r["said"]
      for r in cp.rows), [r for r in cp.rows if r["term"] == "KGS"])
check("the line counts the changes", "1 new" in cp.said.text() and "1 gone" in cp.said.text(), cp.said.text())
cp.f_kind.setCurrentText(AK.GONE); app.processEvents()
check("a change kind shows on its own", [r["term"] for r in cp.rows] == ["QRV"], cp.rows)
cp.f_kind.setCurrentIndex(0); app.processEvents()
first = cp.current(); nxt = cp.next_change()
check("Go to next change selects the next line", first is not None and nxt is cp.rows[1], (first, nxt))
cp.table.selectRow(next(i for i, r in enumerate(cp.rows) if r["term"] == "KGS"))
check("a term in the list opens on The list", cp.open_current() == "acrlist" and w.stack.currentWidget() is w.acrlist_page
      and w.acrlist_page.selected() == ["KGS"], w.acrlist_page.selected())
w.go("acrchanges"); app.processEvents()
cp.table.selectRow(next(i for i, r in enumerate(cp.rows) if r["term"] == "ZNT"))
check("4.169.0: a term not in the list opens on Decide, where it is decided", cp.open_current() == "acronyms" and w.stack.currentWidget() is w.acronym_page)
# WF3 (4.167.2): Compare with the draft before (default), the first draft, or any kept check
n_before_reread = len(AK.history(w.ws, cp.rows[0]["volume"]))
w.go("draftacr"); app.processEvents(); file_drafts(); pg.check(); w.go("acrchanges"); app.processEvents()
check("WF3, 4.178.0 (DC2): the same draft read again replaces its reading, still compared with the draft before",
      len(AK.history(w.ws, cp.rows[0]["volume"])) == n_before_reread and (AK.NEW, "ZNT") in {(r["kind"], r["term"]) for r in cp.rows}
      and cp.f_base.isVisibleTo(w) and cp.f_base.currentData() == AK.BEFORE, cp.rows)
cp.f_base.setCurrentIndex(cp.f_base.findData(AK.FIRST)); app.processEvents()
got = {(r["kind"], r["term"]) for r in cp.rows}
check("WF3: against the first draft, what changed since then", (AK.NEW, "ZNT") in got and (AK.GONE, "QRV") in got, sorted(got))
check("WF8: the line and a Gone row name the first draft", cp.said.text().startswith("Against the first draft:")
      and all(r["said"].startswith("In the first draft,") for r in cp.rows if r["kind"] == AK.GONE), (cp.said.text(), cp.rows))
check("WF3: each kept check can be picked", cp.f_base.count() >= 3 and all(cp.f_base.itemText(i).startswith("Compare with")
      for i in range(cp.f_base.count())), [cp.f_base.itemText(i) for i in range(cp.f_base.count())])
cp.f_base.setCurrentIndex(0); app.processEvents()
w.close()
n = sum(checks)
print(f"QT ACRCHANGES 4123 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
