"""4.381.0 (D102), offscreen: an effort shredded before the app read Word's heading numbers opens as it was; Shred offers the
numbers in one line, adds them on its button, Undo takes them back, and Leave as They Are ends the offer. Fictional."""
import copy, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import effort as E
import wordnumber_fixture as F
import wordnumbers as WN
from wordnumber_fixture import p
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, numberline as NL
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ONE = F.docx(os.path.join(tmp, "Attachment J-1.docx"), F.ATTACHMENT)
TWO = F.docx(os.path.join(tmp, "Attachment J-2.docx"), p("Scope", "Heading1") + p("The contractor shall mow the lawn."))
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
now = WN.of
WN.of = lambda *a: {}                                     # as 4.380.0 read a Word file
w.read_page.read([ONE, TWO], os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
WN.of = now
pg = w.assign_page
line = pg.number_line


def settle(until=lambda: False, n=10):
    for _ in range(n):
        app.processEvents(); time.sleep(0.02)
        if until():
            break


def row(words):
    return next(it for it in pg.M.items if words in it["text"])


N1, N2 = "Attachment J-1.docx", "Attachment J-2.docx"
line.read.clear()
was = copy.deepcopy(pg.M.items)
pg.open_file(N1); settle()
check("the line offers the numbers", not line.isHidden() and "20 pieces" in line.say.text(), line.say.text())
check("nothing changed by opening the document", pg.M.items == was)
check("the line fits the page and its words show", line.width() <= pg.width() and line.say.height() >= line.say.heightForWidth(line.say.width()), (line.width(), pg.width()))
r = row("operate the relay"); had, r["section"] = r["section"], "9.9"
pg.after(""); settle()
check("a row changed meanwhile is out of the count", "19 pieces" in line.say.text(), line.say.text())
r["section"] = had; pg.after(""); settle()
if os.environ.get("SHOT"):
    w.grab().save(os.environ["SHOT"])
line.button.click(); settle()
check("the button adds them", row("deliver the flight software")["section"] == "4.3.1", row("deliver the flight software"))
check("... to this document only", row("mow the lawn")["section"] == "")
check("the line goes", line.isHidden())
check("Undo says what it puts back", "section numbers" in pg.R.undo_label(), pg.R.undo_label())
pg.do_undo(); settle()
check("Undo puts it back, and the offer returns", row("deliver the flight software")["section"] == "" and not line.isHidden(), row("deliver the flight software"))
line.button.click(); settle()

NL.INLINE = 0                                             # a large document: read on a worker
pg.open_file(N2)
check("a large one does not hold the page", line.isHidden() and line.worker is not None)
settle(lambda: not line.isHidden(), 300)
check("... and is offered when it is read", not line.isHidden(), line.say.text())
line.read.clear(); pg.open_file(N2); pg.open_file(N1); settle(n=60)
check("an answer for a document no longer on the page is not shown", line.isHidden(), line.say.text())
pg.open_file(N2); settle(lambda: not line.isHidden(), 300)
line.no.click(); settle()
check("Leave as They Are: nothing changes and the line goes", line.isHidden() and row("mow the lawn")["section"] == "")
import compliance as C
pg.M.save()
M2 = C.Matrix(pg.M.path).load()
import numberoffer as NO
check("... and it is remembered with the effort", N2 in (__import__("setupdoc").setup_of(M2 or pg.M).get(NO.LEFT) or []))
pg.open_file(N2); settle(n=40)
check("... not offered again", line.isHidden())

check("one read is kept for each document, not one for each time it was saved", len(line.read) <= 2 and line.keep(("p", N1, 1, 1, ""), None) is None
      and [k[1] for k in line.read].count(N1) == 1, list(line.read))

print(f"QT NUMBER LINE {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
from hangguard import end
end(0 if all(checks) else 1)
