"""GS1 (4.265.0, open item 211), offscreen: the graphics spelling check in Copy Review and on the Graphics tab. Review
reads the draft's figures with its text: the planted typo is a finding naming its figure, the unsure word sits in Check
by eye; the selected word shows its cut-out and "Did you mean"; its answers are Misspelled, Skip here, Scan misread...
(the reader's fixes list) and Right word (the Style Sheet); Make the edited copy writes the Misspelled word as a comment
on the figure's caption; off on Rules, nothing is read. On Drafts > Graphics, a picture's Check says "Spelling: N word(s)
to check" and shows them in Copy Review. The picture reader is a stand-in. Fictional (Kestrel)."""
import hashlib, io, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A, picpool as PP
import docversions as DV, effort as E, figspell as FSP, ocrfixes, workspace as W
from PIL import Image, ImageDraw
from docx import Document
from docx.shared import Inches
from PySide6.QtWidgets import QApplication, QMessageBox
said, asked = [], []
QMessageBox.information = staticmethod(lambda *a, **k: said.append(a[2] if len(a) > 2 else ""))
QMessageBox.question = staticmethod(lambda *a, **k: (asked.append(a[2] if len(a) > 2 else ""), QMessageBox.Yes)[1])
from skqt import design as D
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


READ = {}


def fake_detail(data):
    r = READ.get(hashlib.sha1(data).hexdigest(), [])
    return "\n".join(t for _b, t, _c, _h in r), r


A._ocr_detail = fake_detail
A._ocr_raw = lambda b: fake_detail(b)[0]
A.ocr_signature = lambda: "reader-gs1"


def picture(n, readings):
    im = Image.new("RGB", (400, 120 + n), "white"); ImageDraw.Draw(im).text((10, 10), f"Kestrel figure {n}", fill="black")
    b = io.BytesIO(); im.save(b, "PNG")
    READ[hashlib.sha1(b.getvalue()).hexdigest()] = readings
    return b.getvalue()


P1 = picture(1, [((20, 30, 220, 50), "Telemtry Downlink", 0.95, "read")])
P2 = picture(2, [((20, 30, 260, 50), "Grond Radiator Panel", 0.41, "read")])
P3 = picture(3, [((20, 30, 260, 50), "Ranging Beacom Array", 0.94, "read")])

cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
draft = os.path.join(ED, "Kestrel Volume 2.docx")
d = Document()
d.add_heading("2.1 Kestrel Ground Segment", 2)
d.add_paragraph("The ground segment carries telemetry to the operations center.")
for k, data in enumerate((P1, P2, P3), 1):
    d.add_picture(io.BytesIO(data), width=Inches(3))
    d.add_paragraph(f"Figure 2-{k}. Kestrel ground view {k}")
d.save(draft)
GPIC = os.path.join(ED, "uplink_view.png")
with open(GPIC, "wb") as fh:
    fh.write(picture(4, [((10, 20, 210, 40), "Uplnk Scheduler", 0.9, "read")]))
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
lib = DV.Library(ws.p("documents")).load()
dG, _v = lib.add(GPIC, [], doc_name="Uplink view", category="graphics")

app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
A._OCR_CACHE.clear(); PP.reset()
found = pg.add_files([draft], run=True)
fig = [f for f in found if f["rule"] == FSP.RULE]
words = {f["hit"]: f for f in fig}
check("Review reads the draft's figures with its text", {"Telemtry", "Grond", "Beacom"} <= set(words), sorted(words))
check("... the typo names its figure and its suggestion", words["Telemtry"]["section"].startswith("Figure 2-1")
      and words["Telemtry"]["fix"] == "Telemetry" and words["Telemtry"]["group"] == "Mechanics")
check("... the unsure word is in Check by eye, after the sure ones", words["Grond"]["group"] == FSP.BY_EYE
      and found.index(words["Grond"]) > found.index(words["Telemtry"]))
pg.f_group.setCurrentText(FSP.BY_EYE); app.processEvents()
check("Check by eye is a kind in the filter", pg.t.rowCount() == 1, pg.t.rowCount())
pg.f_group.setCurrentIndex(0); app.processEvents()


def row_of(word):
    return next(i for i in range(pg.t.rowCount()) if next(f for f in pg.found if f["key"] == pg.t.item(i, 0).data(0x0100))["hit"] == word)


pg.t.selectRow(row_of("Telemtry")); app.processEvents()
html = pg.detail.toHtml()
check("the selected word shows its cut-out and Did you mean", "figspell://cut" in html and "Did you mean" in pg.detail.toPlainText()
      and "Telemetry" in pg.detail.toPlainText(), pg.detail.toPlainText())
check("... its answers: Misspelled, Skip here, Scan misread..., Right word",
      [b.text() for b in (pg.b_acc, pg.b_skip, pg.b_off, pg.b_sheet)] == ["Misspelled", "Skip here", "Scan misread...", "Right word"])
pg.mark("Accepted"); app.processEvents()
check("Misspelled: kept for the edited copy", pg.t.item(row_of("Telemtry"), 5).text() == "Misspelled")
pg.t.selectRow(row_of("Beacom")); app.processEvents()
check("Scan misread: the reader's fixes list learns it", pg.scan_misread(right="Beacon") == "Beacon"
      and ["Beacom", "Beacon", "Graphics spelling"] in ocrfixes.rows() and "Beacom" not in {f["hit"] for f in pg.found}, ocrfixes.rows())
pg.t.selectRow(row_of("Grond")); app.processEvents()
pg.to_sheet()
check("Right word: on the Style Sheet, and gone from the list", "Grond" in pg.sheet()["words"] and "Grond" not in {f["hit"] for f in pg.found})
again = {f["hit"] for f in pg.run() if f["rule"] == FSP.RULE}
check("... the next review finds neither again", "Grond" not in again and "Beacom" not in again and "Telemtry" in again, again)
for f in pg.found:
    if f["hit"] == "Telemtry":
        pg.status[f["key"]] = "Accepted"
out = pg.make_copy(os.path.join(tmp, "edited.docx"))
com = zipfile.ZipFile(out).read("word/comments.xml").decode("utf-8")
check("Make the edited copy: a comment on the figure", "Spelling in the graphic: Telemtry &gt; Telemetry" in com, com[:400])
import ruleset as RS
RS.set_on(w.config_dir, "fig_spelling", False, w.ws)
check("off on Rules: the figures are not checked", not any(f["rule"] == FSP.RULE for f in pg.run()))
RS.set_on(w.config_dir, "fig_spelling", True, w.ws)

# ---- the Graphics tab's Check
w.go("graphics"); app.processEvents()
gp = w.graphics_page
gp.select("doc:" + dG["id"])
got = gp.check_list(); app.processEvents()
check("a picture's Check says its spelling", asked and "Spelling: 1 word(s) to check." in asked[-1], asked)
check("... and shows the words in Copy Review", w.stack.currentWidget() is pg and [f["hit"] for f in pg.found if f["rule"] == FSP.RULE] == ["Uplnk"]
      and got["spelling"][0]["fix"] == "Uplink", [f["hit"] for f in pg.found])
pg.status = {f["key"]: "Accepted" for f in pg.found if f["rule"] == FSP.RULE}
check("a graphic file's word is never written into a draft's edited copy", pg.make_copy(os.path.join(tmp, "edited2.docx")) is None)
w.close()
n = sum(checks)
print(f"QT FIGSPELL 4265 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
