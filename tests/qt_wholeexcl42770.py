"""WX-A (4.277.0; his words 2026-12-21 16:06 MT: "for something that grabs a part of a word or serial number or doc number
or something, I want to be able to select the whole thing and combine in the find and still have the chance to add it to
the list or not. ... grab the whole EX- and the numbers, tell it that this is the read and send it to the Exclusion list
of my choice"; his card 16:09 MT: "In the Edit the find panel"). Offscreen: with Edit the find holding a longer term
that holds the find (KX-4410027 for KX), the panel offers Exclusion list: this effort and Exclusion list: every effort;
either puts the whole term on that list, KX inside it is part of it, KX written alone stays a find; Undo takes both back.
A misreading typed in the box shows neither. Fictional (the Kestrel set) and invented numbers."""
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
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docx, openpyxl
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import acrselbar as SB, acrdecide as DC
import acrskip as SK, exclusionlists as XL, effortbookfile as EBF
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.OCR_FIXES_FILE = os.path.join(tmp, "ocr_corrections.csv")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
wb = openpyxl.Workbook(); wb.active.title = "Read me"; wb.save(EBF.book_path(LIST, "Kestrel"))
d = docx.Document()
d.add_heading("1. SCOPE", 1)
d.add_paragraph("The tag on the rack reads KX-4410027 in black. The KX valve opens first.")
SOW = os.path.join(tmp, "Kestrel_Tag_SOW.docx"); d.save(SOW)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 1016); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
op = ap.onpage
ap.scan([SOW])
t0 = time.time()
while ap.worker is not None and time.time() - t0 < 300:
    app.processEvents(); time.sleep(0.05)
ap.fill(); app.processEvents()
s = ap.session


def show(part):
    key = next(op.list.item(i).data(0x0100) for i in range(op.list.count()) if part in str(op.list.item(i).data(0x0100)))
    op.go(key); op.wait(); app.processEvents()


def open_kx():
    show("SCOPE")
    idx = [i for i, x in enumerate(op.items) if x.get("term") == "KX" and op.visible(i) and not x.get("behind")]
    op.select(idx[:1]); app.processEvents()
    if op.bar is not None and op.bar.kind != "decide":           # a part of a longer find: decide it as a term here
        SB.keep_part(op); app.processEvents()
    b = op.bar
    SB.key(op, "F"); app.processEvents()
    return b


def highlight(words):
    cur = op.text.textCursor()
    at = op.text.toPlainText().index(words)
    cur.setPosition(at); cur.setPosition(at + len(words), QTextCursor.KeepAnchor); op.text.setTextCursor(cur)
    op.text_selected(); app.processEvents()


n0 = (s.results.get("KX") or {}).get("count") or 0
check("the read finds KX, inside the number and alone", n0 >= 2, s.results.get("KX"))
b = open_kx()
check("Edit the find is open on KX", b is not None and b.fix_w.isVisibleTo(b) and b.cand.text() == "KX")
check("... no exclusion choice while the box holds the find as read",
      not any(x.isEnabled() for x in b.fix_excl.values()), {k: x.isEnabled() for k, x in b.fix_excl.items()})   # 4.282.0: greyed
highlight("KX-4410027")
check("highlighting the whole number puts it in the box", b.cand.text() == "KX-4410027", b.cand.text())
check("... the panel offers both exclusion lists, in his words",
      [x.text() for x in b.fix_excl.values() if x.isVisibleTo(b)] == ["Ordinary word", "Exclusion list: this effort",
                                                                     "Exclusion list: every effort"],
      [x.text() for x in b.fix_excl.values()])
check("... each says on hover that KX alone is still found", "KX alone" in b.fix_excl["effort"].toolTip()
      and "any effort" in b.fix_excl["every"].toolTip(), b.fix_excl["effort"].toolTip())
check("... beside Add KX-4410027 to effort list (adding is still a choice)", b.fix_add.text() == "Add KX-4410027 to effort list")
b.cand.setText("KQ"); app.processEvents()
check("a misreading fixed instead (KQ; his words 16:28 MT: \"I need to be able to fix a read too and mark it as an "
      "ordinary word, add to exclusion list\"): the three choices stay, for the corrected read",
      all(x.isVisibleTo(b) for x in b.fix_excl.values()) and "read as KQ" in b.fix_excl["every"].toolTip(),
      b.fix_excl["every"].toolTip())
b.cand.setText("KX-4410027"); app.processEvents()

b.fix_excl["effort"].click(); app.processEvents()
check("this effort: the whole number on the effort's Exclusion List", XL.where_left_out("KX-4410027", s) is not None
      and XL.where_left_out("KX-4410027", s)[0] == "effort", XL.where_left_out("KX-4410027", s))
check("... KX itself on no list and not Not a term", XL.where_left_out("KX", s) is None
      and (s.effort.rows.get("KX") or {}).get("Status") != E.NOT, (XL.where_left_out("KX", s), s.effort.rows.get("KX")))
check("... KX inside the number is part of it; KX alone is still a find", (s.results.get("KX") or {}).get("count") == n0 - 1
      and not (s.results.get("KX") or {}).get("excluded"), s.results.get("KX"))
check("... the number is not on the effort list", (s.effort.rows.get("KX-4410027") or {}).get("Status") != E.IN)
line = op.undo["line"] if op.undo else ""
check("... the line says where it went and that KX inside it is part of it", line.startswith("KX-4410027: on this effort's")
      and "KX inside KX-4410027" in line, line)
op.undo_last(); app.processEvents()
check("Undo: off the effort's list and KX counted as before", XL.where_left_out("KX-4410027", s) is None
      and (s.results.get("KX") or {}).get("count") == n0, (XL.where_left_out("KX-4410027", s), s.results.get("KX")))

b = open_kx()
highlight("KX-4410027")
b.fix_excl["every"].click(); app.processEvents()
# 4.276.0 (merged with DN-A 4.275.0, his card "Both ways, no extra question"): a document number sent to an exclusion
# list writes its letters' rule (KX#), which leaves out this number and every other KX number
NUM_ROWS = {"KX-4410027", __import__("docnumbers").rule_term("KX")}
check("every effort: the whole number on the shared Exclusion Lists", (XL.where_left_out("KX-4410027", s) or ("",))[0] == "every"
      and NUM_ROWS & set(SK.terms()), (XL.where_left_out("KX-4410027", s), sorted(SK.terms())))
check("... KX not on it", "KX" not in SK.terms())
op.undo_last(); app.processEvents()
check("Undo: off the shared workbook", not NUM_ROWS & set(SK.terms()) and XL.where_left_out("KX-4410027", s) is None)
# 4.277.0 (his card 16:20 MT: "Yes, and nothing pre-picked"): a meaning typed on the card goes with the longer term
from PySide6.QtTest import QTest
show("SCOPE")
idx = [i for i, x in enumerate(op.items) if x.get("term") == "KX" and op.visible(i) and not x.get("behind")]
op.select(idx[:1]); app.processEvents()
if op.bar is not None and op.bar.kind != "decide":
    SB.keep_part(op); app.processEvents()
b = op.bar
if getattr(b, "typed", None) is not None:
    b.typed.setFocus(); QTest.keyClicks(b.typed, "Kestrel rack tag number"); app.processEvents()
SB.key(op, "F"); app.processEvents()
highlight("KX-4410027")
b.fix_excl["effort"].click(); app.processEvents()
row = next((r for r in XL.read(XL.effort_book(s))[XL.ACRONYMS] if r["term"] in NUM_ROWS), None)
check("a meaning typed on the card goes with the whole number", row is not None and row["meaning"] == "Kestrel rack tag number", row)
op.undo_last(); app.processEvents()
b = open_kx()
highlight("KX-4410027")
b.fix_excl["effort"].click(); app.processEvents()
row = next((r for r in XL.read(XL.effort_book(s))[XL.ACRONYMS] if r["term"] in NUM_ROWS), None)
check("... none typed or clicked: no meaning", row is not None and row["meaning"] == "", row)
op.undo_last(); app.processEvents()

# a fixed read: the corrected text goes on the list picked, the misread is Not a term here as any fix
b = open_kx()
b.cand.setText("KQ"); app.processEvents()
b.fix_excl["effort"].click(); app.processEvents()
check("a fixed read to this effort's list: KQ on it, not KX", (XL.where_left_out("KQ", s) or ("",))[0] == "effort"
      and XL.where_left_out("KX", s) is None, (XL.where_left_out("KQ", s), XL.where_left_out("KX", s)))
check("... KX is Not a term in this effort, as any fixed read", (s.effort.rows.get("KX") or {}).get("Status") == E.NOT,
      s.effort.rows.get("KX"))
line = op.undo["line"] if op.undo else ""
check("... the line says both", line.startswith("KQ: on this effort's") and "KX is read as KQ" in line, line)
op.undo_last(); app.processEvents()
check("Undo: KQ off the list and KX to decide again", XL.where_left_out("KQ", s) is None
      and (s.effort.rows.get("KX") or {}).get("Status") != E.NOT, (XL.where_left_out("KQ", s), s.effort.rows.get("KX")))
b = open_kx()
b.cand.setText("KEY"); app.processEvents()
b.fix_excl["ordinary"].click(); app.processEvents()
got = XL.where_left_out("KEY", s)
check("a read fixed to an ordinary word: KEY on the shared Ordinary Words list", got is not None
      and got[1] == XL.TERMINOLOGY, got)
op.undo_last(); app.processEvents()
check("Undo: off Ordinary Words", XL.where_left_out("KEY", s) is None, XL.where_left_out("KEY", s))

# his words 16:31 MT: "make sure fixing the find and selecting to make a term has the subscript superscript and such tooling"
b = open_kx()
check("Edit the find has Symbols, Subscript, Superscript and Normal", sorted(getattr(b, "cand_tools", {})) ==
      ["normal", "sub", "sup", "symbols"] and all(x.isVisibleTo(b) for x in b.cand_tools.values()))
DC_ = __import__("skqt.decidecard", fromlist=["x"])
DC_.back(op, b); app.processEvents()
op.select([]); app.processEvents()
highlight("black")
nb = op.bar
check("text highlighted to make a term: its Term box has the same four tools", nb is not None
      and sorted(getattr(nb, "term_tools", {})) == ["normal", "sub", "sup", "symbols"]
      and all(x.isVisibleTo(nb) for x in nb.term_tools.values()), getattr(nb, "kind", None))
check("... and the Definition box a Symbols button and the right-click menu", nb is not None
      and getattr(nb.dfn, "_sk_symbols", False) and getattr(nb.term, "_sk_symbols", False))
print(f"\n{sum(checks)} of {len(checks)} checks passed")
hangguard.end(0 if all(checks) else 1)
