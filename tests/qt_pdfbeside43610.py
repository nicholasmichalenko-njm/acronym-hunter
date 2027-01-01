"""4.361.0 (PW-2, open item 291), offscreen: a line of the report opens the PDF page beside the Word text, with the place marked on
both, Back and Next through every place, and Close back to the report. Fictional content."""
import hashlib, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docxw
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from pdfmake import make_pdf
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


SUBJ = ("orbit crew", "ground team", "launch lead", "flight cell", "cargo group")
rows = lambda p: [f"In week {p * 20 + k} the {SUBJ[k % 5]} signs plan number {p * 31 + k * 7} for the relay." for k in range(20)]     # noqa: E731
sheets = [rows(p) for p in range(5)]
d = docxw.Doc()
for p in sheets:
    for t in p:
        d.para(t.replace("plan number 45 ", "plan number 46 "))
docx = os.path.join(tmp, "Volume I Technical.docx"); d.save(docx)
pdf = make_pdf(os.path.join(tmp, "Volume I Technical.pdf"), [sheets[i] for i in (0, 1, 3, 2, 4)] + [[]], comment=(4, "Rita", "is this still true?"))

cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
f = w.home_page.start; f.name.setText("Kestrel"); f.saved.choose(tmp); f.create(); app.processEvents()
w.go("finalcheck"); app.processEvents()
fp = w.finalcheck_page
fp.add_volumes([docx]); fp.set_pdf(pdf, docx=docx)
before = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (docx, pdf)]
fp.check(); app.processEvents()


def items():
    out = []

    def walk(it):
        out.append(it)
        for k in range(it.childCount()):
            walk(it.child(k))
    for k in range(fp.tree.topLevelItemCount()):
        walk(fp.tree.topLevelItem(k))
    return out


def on_page(path, page, box):
    """The words the PDF has under a mark, which is measured from the page's top."""
    import pypdfium2
    doc = pypdfium2.PdfDocument(path)
    try:
        h = doc[page - 1].get_size()[1]
        return " ".join(doc[page - 1].get_textpage().get_text_bounded(box[0] - 1, h - box[3] - 1, box[2] + 1, h - box[1] + 1).split())
    finally:
        doc.close()


import finalpdf as FP
line = lambda name: next(it for it in items() if it.text(0) == name)      # noqa: E731
words = line(FP.WORDS)
check("the line says where it is looked at", words.text(3) == "The PDF beside Word", words.text(3))
check("the different word holds Submit", "holds Submit" in words.text(1), words.text(1))
opened = fp.open_line(words); app.processEvents()
dlg = fp.beside
check("a line opens the window", bool(opened) and dlg is not None and dlg.isVisible())
check("it says which place of how many", dlg.count.text() == "1 of 4", dlg.count.text())
check("the PDF page is on the left, with the place marked", dlg.at["page"] == 2 and dlg.pic.pixmap() and not dlg.pic.pixmap().isNull() and len(dlg.rects) == 1, (dlg.at, dlg.rects))
check("... the mark is on the word that differs", len(dlg.rects) == 1 and on_page(pdf, 2, dlg.rects[0]) == "45", (dlg.rects, dlg.rects and on_page(pdf, 2, dlg.rects[0])))
import skqt.pdfbeside as PB
got = PB.joined_boxes([(100, 50, 112, 62), (109, 48, 125, 62), (111, 50, 118, 62), (124.5, 53, 140, 62)])       # "officer" as a printed PDF gives it
check("a word whose boxes overlap gets one box", got == [(100, 48, 140, 62)], got)
got = PB.joined_boxes([(314.2, 77.6, 318.5, 83.5), (319.8, 75.1, 326.6, 83.5), (327.3, 77.6, 336.7, 83.5)])      # "after", measured on a page
check("... with a gap between its letters too", got == [(314.2, 75.1, 336.7, 83.5)], got)
got = PB.joined_boxes([(100, 50, 140, 62), (72, 64, 110, 76)])
check("... and a stretch that goes on to the next line has one on each", len(got) == 2, got)


class _Text:
    """A page's text as the reader gives it: two words that differ, 1.2 points apart."""
    def get_size(self): return (612, 792)
    def get_textpage(self): return self
    def close(self): pass
    def count_rects(self, a, n): return 1
    def get_rect(self, i): self.n = getattr(self, "n", -1) + 1; return [(100, 700, 120, 706), (121.2, 700, 140, 706)][self.n]


got = PB.rects_of(_Text(), {"page": 1, "spans": [[1, 0, 4], [1, 9, 12]]})
check("two places on one line keep a box each, however near", len(got) == 2, got)
check("the Word text is on the right, with the same word marked, and only it", dlg.marked == ["46"]
      and [p["text"][m[0] - 12:m[0]] for p in dlg.at["word"] for m in p["marks"]] == ["plan number "], (dlg.marked, dlg.at["word"]))
long = {"page": 1, "say": "x", "word": [{"n": k, "text": "The crew loads the pallet and signs the sheet. " * 12, "marks": [[4, 8]] if k == 7 else []} for k in range(9)]}
at = dlg.at; dlg.at = long; dlg.show_word(); app.processEvents(); app.processEvents()
check("a mark far down the Word text is brought into view", dlg.word.verticalScrollBar().value() > 0, dlg.word.verticalScrollBar().maximum())
dlg.at = at; dlg.show_word()
check("one line on what to do", "Word" in dlg.todo.text() and "save the PDF again" in dlg.todo.text(), dlg.todo.text())
check("Back is off on the first", not dlg.b_back.isEnabled() and dlg.b_next.isEnabled())
dlg.b_next.click()
check("Next goes to the next problem of the volume", "swapped" in dlg.what.text() and dlg.count.text() == "2 of 4" and dlg.at["page"] == 3, (dlg.what.text(), dlg.count.text()))
dlg.b_next.click()
check("... a comment, marked where it is on the page", "Rita" in dlg.what.text() and dlg.at["page"] == 5 and len(dlg.rects) == 1, (dlg.what.text(), dlg.rects))
check("... to be taken out in the PDF", "comment out" in dlg.todo.text(), dlg.todo.text())
dlg.b_next.click()
check("... the blank page, and Next is off on the last", "blank" in dlg.what.text() and not dlg.b_next.isEnabled(), dlg.what.text())
dlg.b_back.click()
check("Back goes back", dlg.count.text() == "3 of 4")
dlg.b_close.click(); app.processEvents()
check("Close goes back to the report", not dlg.isVisible() and w.stack.currentWidget() is fp)
fp.open_line(line(FP.BLANK)); app.processEvents()
check("a line opens on its own place", fp.beside.count.text() == "4 of 4", fp.beside.count.text())
check("the window fits a laptop's screen", fp.beside.minimumSizeHint().width() <= 1000 and fp.beside.minimumSizeHint().height() <= 640, fp.beside.minimumSizeHint())
fp.beside.keyPressEvent(__import__("PySide6.QtGui", fromlist=["x"]).QKeyEvent(__import__("PySide6.QtCore", fromlist=["x"]).QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
check("Escape closes it", not fp.beside.isVisible())
check("a line with nothing to show opens nothing", fp.open_line(line(FP.MARKS)) is False)
check("both files are unchanged byte for byte", before == [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (docx, pdf)])
last = w.ws.get("final_last")
fp.last = None; fp.refresh(); app.processEvents()
check("after a restart the kept report still opens it", fp.open_line(line(FP.WORDS)) and fp.beside.count.text() == "1 of 4")
fp.beside.close()
os.remove(pdf)
check("the PDF is gone: it says so, and nothing breaks", fp.open_line(line(FP.WORDS)) and "not found" in fp.beside.missing.text() and fp.beside.missing.isVisibleTo(fp.beside), fp.beside.missing.text())
fp.beside.close()
print(f"QT PDF BESIDE WORD 43610 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if all(checks) else 1)
