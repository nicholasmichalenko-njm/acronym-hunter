"""4.359.0 offscreen (found by trying W17 on the made-up test files): a run of text that itself holds line breaks, such as a table of
contents another program wrote, is one paragraph on the page of Redlining and Reviewer Markups. A mark on it, or after it, drew its other lines a
second time and put later marks on the wrong lines. Fictional content (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"
import types
import redlinedoc as RD
from _redlinekit import docx, p, r
from PySide6.QtWidgets import QApplication
from skqt.redlineview import PageView
import hangguard
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([])
path = docx(os.path.join(tempfile.mkdtemp(), "toc.docx"), p(r("1 Approach\n1.1 Vehicle Concept\n2 Schedule")) + p("The vehicle is ready.") + p("The schedule is fixed."))
doc = RD.Doc(path); T = [b["text"] for b in doc.blocks]
work = types.SimpleNamespace(doc=doc, marks=[])
v = PageView(); v.resize(900, 600); v.show()
v.show_work(work)
app.processEvents()
page = lambda: v.document().toPlainText()   # noqa: E731
whole = "1 Approach\n1.1 Vehicle Concept\n2 Schedule\nThe vehicle is ready.\nThe schedule is fixed."
check("the page reads as the document", page() == whole, page())
check("a paragraph is one block, its line breaks in it", v.document().blockCount() == 3, v.document().blockCount())
mark = lambda i, n, words: {"id": i, "kind": "Comment", "para": n, "s": T[n].index(words), "e": T[n].index(words) + len(words), "new": "", "note": "x"}   # noqa: E731
work.marks = [mark("a", 0, "Concept"), mark("b", 2, "fixed")]
v.redraw(); v.light("a"); v.light("b"); v.light("a"); app.processEvents()
check("marking and lighting it draws nothing twice", page() == whole, page())
lit = []
b = v.document().begin()
while b.isValid():
    it = b.begin()
    while not it.atEnd():
        f = it.fragment()
        if f.charFormat().background().style().value:
            lit.append(f.text())
        it += 1
    b = b.next()
check("each mark is on its own words", lit == ["Concept", "fixed"], lit)
print("PAGE BREAKS 43590", "OK" if all(checks) else "FAILED", f"({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
