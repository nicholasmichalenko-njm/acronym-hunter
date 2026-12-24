"""4.351.0 offscreen (SM-A, open item 273): Suggest Meanings on Decide. His words 2026-12-24 15:39 MT: "Does this also show where the
proposed meaning was found to assist with deciding of the find was right"; his cards: "Yes, as one review list", "Add it to the
Effort List". Fictional content (the Kestrel program)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx
from skqt import design as D
from skqt.mainwin import MainWindow
import acrdoubt as DB
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
os.makedirs(A.DATA_DIR, exist_ok=True)
A.DB_FILE = os.path.join(A.DATA_DIR, "acronym_database.csv")
with open(A.DB_FILE, "w", encoding="utf-8-sig") as fh:
    fh.write("Term,Definition,Category,Action\nPDR,Preliminary Design Review,Acronym,Include\nKAX,Kestrel Air Exchange,Acronym,Include\n"
             "KQV,Kestrel Quick Vehicle,Acronym,Include\nKQV,Kestrel Quality Vault,Acronym,Include\n")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)


def make(name, heads):
    d = docx.Document()
    for h, text in heads:
        d.add_heading(h, 1); d.add_paragraph(text)
    p = os.path.join(tmp, name); d.save(p)
    return p


SOW = make("Kestrel_A_SOW.docx", [("1. SCOPE", "The Preliminary Design Review (PDR) is held first. The KTX runs."),
                                  ("2. PLAN", "The Kestrel Ground Station is staffed daily. The KQV and the KAX are read."), ("3. END", "The KXQ closes.")])
from reportlab.pdfgen import canvas
PDF = os.path.join(tmp, "Kestrel_C_Spec.pdf")
c = canvas.Canvas(PDF); c.drawString(72, 700, "The Kestrel Mission Bus carries every signal."); c.drawString(72, 300, "Each KMB port is sealed."); c.showPage(); c.save()
ICD = make("Kestrel_B_ICD.docx", [("1. BOX", "The PDR stores frames. The Payload Data Recorder (PDR) has two ports. The Kestrel Safety Office (KSO) signs."),
                                  ("2. PARTS", "The Kestrel Quality Vault is locked. The KGS listens, and the KXQ is stored.")])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage


def scan(paths):
    ap.scan(paths)
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 300:
        app.processEvents(); time.sleep(0.05)
    ap.fill(); app.processEvents()
    return ap.session


s = scan([SOW, ICD, PDF])
from skqt import suggestmeanings as SG, acrmove as MV

check("the button is on Decide's bar, and nothing opened by itself", ap.b_suggest.text() == "Suggest Meanings" and ap.b_suggest.isVisibleTo(ap)
      and "Suggest Meanings" in ap.decide_bar.labels() and getattr(ap, "suggest_dlg", None) is None, ap.decide_bar.labels())
check("the two lines that added several at once are gone from Decide", not ap.bulk.isVisibleTo(ap) and ap.bulk.text() == "", ap.bulk.text())
s.exclude(["KTX"], True); ap.fill()


def opened():
    d = SG.open_(ap, run=False)
    t0 = time.time()
    while d.reading and time.time() - t0 < 60:
        app.processEvents(); time.sleep(0.02)
    d.show(); app.processEvents()
    return d


def group(d, g):
    return [r["term"] for r in d.rows if r["group"] == g]


before = {t: x.get("effort") for t, x in s.results.items()}
d = opened()
check("nothing is added by looking", before == {t: x.get("effort") for t, x in s.results.items()})
check("strong: only a list has it, or written beside the term", group(d, "strong") == ["KAX", "KSO"], [(r["term"], r["group"], r["note"]) for r in d.rows])
check("to check: first letters, several meanings, a disagreement", group(d, "check") == ["KGS", "KMB", "KQV", "PDR"], group(d, "check"))
check("no meaning found is left blank", group(d, "none") == ["KXQ"], group(d, "none"))
check("Not a Term is not listed", "KTX" not in [r["term"] for r in d.rows])
heads = [d.tree.topLevelItem(i).text(0) for i in range(d.tree.topLevelItemCount())]
check("three groups with their counts", heads == ["Strong (2)", "Check Each One (4)", "No Meaning Found (1)"], heads)
check("no percentage anywhere", not any("%" in x for x in heads + [d.html_of(r) .replace("100%", "") for r in d.rows]))

d.pick("KGS"); app.processEvents()
h = d.html_of(d.row("KGS"))
check("a row says the meaning, the place and the sentence, the matching words marked", "Kestrel Ground Station" in h and "2. PLAN" in h and "is staffed daily" in h
      and "<b" in h.split("staffed")[0].split("PLAN")[1], h)
check("the Preview opens where the meaning is written", d.fv.locs == [d.row("KGS")["meanings"][0]["sources"][0]["where"]] and "Ground" in d.fv.text.toPlainText()
      and d.fv.state == "text" and d.fv.finds, (d.fv.locs, d.fv.state, d.fv.where.text()))
d.look("used"); app.processEvents()
check("... and a switch shows where the acronym is used", "KGS" == d.fv.term and "Kestrel_B_ICD" in d.fv.locs[0] and "listens" in d.fv.text.toPlainText(), (d.fv.term, d.fv.locs))
d.pick("KMB"); d.fv.wait(); app.processEvents()
at = d.fv.finds[0][1] if d.fv.finds else None
check("on a PDF page the meaning is boxed", d.fv.state == "picture" and at is not None, d.fv.state)
check("... one place, so no Previous and Next Use", not d.fv.b_fprev.isVisibleTo(d) and not d.fv.b_fnext.isVisibleTo(d))
check("... and the meanings take no more room than they need", d.means.height() < 90, d.means.height())
d.look("used"); d.fv.wait(); app.processEvents()
check("... and the switch boxes the acronym on the same page, not the meaning again", d.fv.finds and d.fv.finds[0][1] > at + 50, (at, d.fv.finds))
d.pick("KQV"); app.processEvents()
check("several meanings are listed, the one written in the text first and picked", [b.text() for b in d.radios] == ["Kestrel Quality Vault", "Kestrel Quick Vehicle"]
      and d.radios[0].isChecked() and d.edit.text() == "Kestrel Quality Vault", [b.text() for b in d.radios])
d.radios[1].click()
check("... another one picked goes in the box", d.edit.text() == "Kestrel Quick Vehicle")
d.pick("KAX"); app.processEvents()
check("a meaning no text has opens where the acronym is used", d.fv.term == "KAX" and d.fv.locs and not d.views["written"].isEnabled(), (d.fv.term, d.fv.locs))
d.pick("KXQ"); app.processEvents()
check("with no meaning there is nothing to accept", not d.b_accept.isEnabled() and d.edit.text() == "")
d.edit.setText("Kestrel Cross Queue")
check("... until he types one", d.b_accept.isEnabled())

d.pick("KGS"); d.edit.setText("Kestrel Ground Station Net"); d.b_accept.click(); app.processEvents()
row = lambda t: s.effort.rows.get(t) or {}
check("Accept adds the term with the meaning as corrected", row("KGS").get("Definition") == "Kestrel Ground Station Net" and row("KGS").get("Status") == "In the list", row("KGS"))
check("... it leaves the list and the next one is open", "KGS" not in [r["term"] for r in d.rows] and d.current()["term"] == "KMB", d.current() and d.current()["term"])
d.b_undo.click(); app.processEvents()
check("Undo takes it off the Effort List and brings the row back", "KGS" not in s.effort.rows and "KGS" in group(d, "check") and d.current()["term"] == "KGS", s.effort.rows.keys())
d.pick("KXQ"); d.b_skip.click(); app.processEvents()
check("Skip only leaves this list", "KXQ" not in [r["term"] for r in d.rows] and "KXQ" not in s.effort.rows)

d.pick("PDR"); app.processEvents()
i = [b.text() for b in d.radios].index("Preliminary Design Review")
d.radios[i].click(); d.b_accept.click(); app.processEvents()
held = {k for k, t in DB.holds(s) if t == "PDR"}
check("a place that spells out another meaning is still held after Accept", held and all("ICD" in k for k in held), held)
check("... and the line says so", "stay" in d.said.text() and "PDR" in d.said.text(), d.said.text())

check("the strong ones are accepted together, by one button that says how many", d.b_all.text() == "Accept All Strong (2)", d.b_all.text())
d.b_all.click(); app.processEvents()
check("... each with its meaning", row("KAX").get("Definition") == "Kestrel Air Exchange" and row("KSO").get("Definition") == "Kestrel Safety Office", (row("KAX"), row("KSO")))
check("... only the strong ones", "KQV" not in s.effort.rows and not d.b_all.isEnabled(), list(s.effort.rows))
d.b_undo.click(); app.processEvents()
check("... one Undo takes them all back", "KAX" not in s.effort.rows and "KSO" not in s.effort.rows and group(d, "strong") == ["KAX", "KSO"], list(s.effort.rows))
d.b_all.click(); app.processEvents()
d.close(); app.processEvents()
check("closed, Decide shows what is left", "KAX" not in ap.terms and "KQV" in ap.terms, ap.terms)
check("... and Decide's own Undo takes back the last press", op.undo is not None, op.undo_lab.text())
MV.undo_last(op); app.processEvents()
check("... the strong ones are to decide again", "KAX" in ap.terms and "KSO" in ap.terms, ap.terms)

d = opened()
check("run again, the one skipped is offered again", "KXQ" in group(d, "none"), group(d, "none"))
d.close(); app.processEvents()

ap.worker = object()
check("while a scan runs it waits, and says so", SG.open_(ap, run=False) is None); ap.worker = None
os.rename(ICD, ICD + ".away")
d = opened()
check("a file that is gone is named; the rest is still searched", "Kestrel_B_ICD.docx" in d.head.text() and "KGS" in group(d, "check"), d.head.text())
d.close(); os.rename(ICD + ".away", ICD)
d = SG.open_(ap, run=False)                      # closed while it reads: nothing left behind, nothing raised
d.close()
t0 = time.time()
while time.time() - t0 < 1.5:
    app.processEvents(); time.sleep(0.02)
check("closing while it reads is safe", d.closed and not d.rows)
shot = os.environ.get("SK_SHOT")
if shot:
    d = opened(); d.pick("KQV"); app.processEvents(); time.sleep(0.2); app.processEvents(); d.grab().save(shot)
print(f"{sum(checks)}/{len(checks)} passed", flush=True)
w.close()
hangguard.end(0 if all(checks) else 1)
