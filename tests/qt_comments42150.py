"""4.215.0 offscreen (CM1; his words 2026-12-17 12:40 MT: "I need to be able to toggle if comments are to be included or
not in a acronym search"). An Include comments box beside Scan again on Decide and in the Acronym Finder: off, a term
written only in a Word comment (or an Excel cell comment) is not found; ticked, it is, and the scan runs again at once.
One setting on this PC. Fictional content (the Kestrel program)."""
import csv, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
A.SETTINGS_FILE = os.path.join(tmp, "settings.json")
import acrcomments as CM, acrwhy
from docx import Document
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
import skqt.acrfast as _AF; _AF.AT_ONCE = True
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


# the places a comment is read from
check("a Word comment is a comment", CM.is_comment("K.docx (Comments)"))
check("a picture inside a Word comment is a comment", CM.is_comment("K.docx (Comments, image 1)"))
check("an Excel cell comment is a comment", CM.is_comment("K.xlsx (Sheet1 comments)"))
check("running text, footnotes, headers and speaker notes are not comments",
      not any(CM.is_comment(x) for x in ("K.docx (para 1-3)", "K.docx (Footnotes)", "K.docx (Header 1)",
                                         "K.pptx (Slide 2 notes)", "K.docx (section '2. Comments', para 4-4)")))
check("off unless ticked", CM.reading() is False)
ch = [("K.docx (para 1-1)", "The KGS mast"), ("K.docx (Comments)", "Ask about ZQX")]
check("off: the matching leaves comments out", CM.keep(ch) == ch[:1])
check("on: the matching keeps them", CM.keep(ch, on=True) == ch)

os.makedirs(os.path.dirname(A.DB_FILE), exist_ok=True)
with open(A.DB_FILE, "w", encoding="utf-8-sig", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["Term", "Definition", "Category", "Action"])
    wr.writerow(["KGS", "Kestrel Ground Station", "Acronym", "Include"])
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
DOC = os.path.join(tmp, "Kestrel_alpha.docx")
d = Document()
p = d.add_paragraph("The KGS team tests the KQZ panel by the KGS hut.")
d.add_comment(p.runs[0], text="Reviewer: spell out ZQXR here?", author="Kestrel Reviewer", initials="KR")
d.save(DOC)

res = A.analyze_batch([DOC], lambda m: None)
check("off: a term only in a comment is not found", "ZQXR" not in res and {"KGS", "KQZ"} <= set(res), sorted(res))
CM.set_reading(True)
res = A.analyze_batch([DOC], lambda m: None)
check("on: the comment's term is found, at its place in the comments",
      "ZQXR" in res and any(CM.is_comment(x) for x in res["ZQXR"]["locations"]), sorted(res))
CM.set_reading(False)
check("the setting is kept on this PC", A.load_settings().get(CM.KEY) is False)


def wait(ap):
    t0 = time.time()
    while ap.worker is not None and time.time() - t0 < 240:
        app.processEvents(); time.sleep(0.05)
    app.processEvents()


app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
box = getattr(ap, "comments_box", None)
from skqt import acrfilter as FI
check("Decide has Include comments, in Filter (4.310.0)", box is not None and box.text() == "Include comments"
      and "Include comments" in [a.text() for a in FI.menu(ap).actions()] and not box.isVisibleTo(w), box and box.text())
check("it starts unticked", box is not None and not box.isChecked())
ap.scan([DOC]); wait(ap)
s = ap.session
check("the scan found the typed terms and not the comment's", {"KGS", "KQZ"} <= set(s.results) and "ZQXR" not in s.results,
      sorted(s.results))
why = acrwhy.why(s, "ZQXR")
check("Why is a term missing? says it was only in comments", any("only in comments" in r for r in why["reasons"]), why)
box.setChecked(True); wait(ap)
check("ticking it scans again at once and the comment's term is found", "ZQXR" in ap.session.results, sorted(ap.session.results))
check("ticked is kept", CM.reading() is True)
box.setChecked(False); wait(ap)
check("unticking it takes the comment's term away again", "ZQXR" not in ap.session.results, sorted(ap.session.results))

from skqt.acrtool import AcronymToolWindow
tw = AcronymToolWindow(cfg)
check("the Acronym Finder has the same box", tw.comments_box.text() == "Include comments" and not tw.comments_box.isChecked())
CM.set_reading(True)
tw2 = AcronymToolWindow(cfg)
check("the Finder's box shows the one setting", tw2.comments_box.isChecked())
CM.set_reading(False)

n = sum(checks)
print(f"INCLUDE COMMENTS {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
