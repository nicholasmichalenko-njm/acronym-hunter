"""4.107.0 offscreen: Quick tools work into an effort, fifth step: Reviewer markups keeps its work (Nicholas 2026-12-03
00:21 MT: "In the work"). Before, its Word file was written beside the PDF (or beside our Word file), nothing joined
Documents, and the page kept nothing: the list of markups lived only in the Word file's sidecar. Now, with no effort
open, the reviewer's PDF is kept as quick work under its own name with nothing asked: it is in Documents as one of our
drafts (not To redline), its Word file is in the work's Redlines folder with its list of markups, and the page
lists them. Move to an effort... carries the PDF and the Word file with its list, into a new effort and into one that
exists, and the page there opens on the work. With an effort open the tool works in that effort, and our own Word file
is never changed or moved. Fictional (Kestrel, Heron)."""
import os, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT MARKUPS KEEP 41070")
import app_gui as A
import deliverables as DL, docversions as DV, effortfolders as EF, effortrec as RR, quickhomes as QH, redlinecopy as RC, redlineprep as RP
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


S = os.path.join(A.BASE_DIR, "test_samples", "comments")
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
loose = os.path.join(tmp, "loose"); os.makedirs(loose)
REVIEW = os.path.join(loose, "Kestrel Volume I review.pdf"); shutil.copy2(os.path.join(S, "C01_prose_commented.pdf"), REVIEW)
SECOND = os.path.join(loose, "Kestrel Volume II review.pdf"); shutil.copy2(os.path.join(S, "C01_prose_commented.pdf"), SECOND)
with open(SECOND, "ab") as fh:                               # another file by content, the same markups
    fh.write(b"\n% Volume II\n")
THIRD = os.path.join(loose, "Kestrel SOW to return.pdf"); shutil.copy2(os.path.join(S, "C01_prose_commented.pdf"), THIRD)
with open(THIRD, "ab") as fh:
    fh.write(b"\n% SOW\n")
MINE = os.path.join(loose, "Our Volume I.docx"); shutil.copy2(os.path.join(S, "C01_prose.docx"), MINE)
with open(MINE, "rb") as fh:
    MINE_BYTES = fh.read()
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump(n=3):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


msgs, toasts, asked = [], [], []
_status, _toast = w.status, w.toast
w.status = lambda m, *a, **k: (msgs.append(m), _status(m, *a, **k))[1]
w.toast = lambda m, *a, **k: (toasts.append(m), _toast(m, *a, **k))[1]
_exec = QDialog.exec
QDialog.exec = lambda self, *a, **k: (asked.append(type(self).__name__), QDialog.Rejected)[1]      # any window that asks is counted
from skqt import quickview as QV
mp = w.markups_page.pane          # 4.359.0: the Word files made from PDFs, on Reviewer Markups > More
lib_of = lambda: DV.Library(w.ws.p("documents")).load()        # noqa: E731
red = lambda: EF.folder(w.effort_path, "redlines", make=False)  # noqa: E731
copies = lambda folder: [f for f in (os.listdir(folder) if folder and os.path.isdir(folder) else []) if f.endswith(".docx")]   # noqa: E731
listed = lambda: [mp.files.item(r, 0).text() for r in range(mp.files.rowCount())] if mp.files.isVisibleTo(w) else []   # noqa: E731
before_loose = sorted(os.listdir(loose))

# ---- no effort open: nothing asked, kept as quick work
w.go("tools"); pump()
w.tools_page.open("markups"); pump()
check("Quick tools' Reviewer markups opens its page with nothing open", w.ws is None and w.stack.currentWidget() is w.markups_page)
out = mp.from_pdf(REVIEW); pump()
NAME = "Kestrel Volume I review"
check("Make a Word file from the PDF, nothing open: the work is kept under the PDF's own name", bool(out) and w.ws is not None
      and w.effort_name == NAME and QH.is_quick(w.efforts, NAME), (out, w.ws is not None and w.effort_name, msgs[-3:]))
check("... nothing was asked", asked == [], asked)
lib = lib_of() if w.ws is not None else None
d = lib.all[0] if lib is not None and lib.all else {}
check("... the reviewer's PDF is in Documents once, as one of our drafts, and not To redline", lib is not None and len(lib.all) == 1
      and d.get("category") == "ours" and lib.returns_of(d) == [], lib and [(x.get("name"), x.get("category"), lib.returns_of(x)) for x in lib.all])
made = copies(red()) if w.ws is not None else []
check("... its Word file is in the work's Redlines folder, not beside the PDF", len(made) == 1 and out and os.path.dirname(out) == red()
      and sorted(os.listdir(loose)) == before_loose, (made, os.listdir(loose)))
side = RC.sidecar(out) if out else None
src = os.path.basename(lib.path_of(d["versions"][-1])) if d else ""
check("... its sidecar holds the list of markups, names the document in Documents and says Reviewer markups made it",
      bool(side) and side.get("markups") is True and len(side.get("comments") or []) >= 3 and side.get("source") == src, side and {k: side.get(k) for k in ("markups", "source")})
check("... the page is open on it: one row, picked, with its markups listed under it", w.stack.currentWidget() is w.markups_page and len(listed()) == 1
      and mp.files.currentRow() == 0 and mp.marks.rowCount() == len((side or {}).get("comments") or []) and mp.marks.rowCount() >= 3,
      (type(w.stack.currentWidget()).__name__, listed(), mp.marks.rowCount()))
check("... each markup says its page and what it became", mp.marks.rowCount() and mp.marks.item(0, 0).text().isdigit()
      and any(mp.marks.item(r, 3).text().startswith(("Tracked", "Word comment")) for r in range(mp.marks.rowCount())))
st = w.unfiled_strip
check("... the line across the page reads Kept in: <name>, with Move to an effort...", st.isVisibleTo(w) and f"Kept in: {NAME}" in st.text.text()
      and st.move.text() == "Move to an effort...", st.text.text())
check("... Redlining does not list it, and Deliverables has no Redline We Return for it", w.redline_page.refresh() is None and w.redline_page.rows == []
      and not [x for x in DL.items(RR.Record(w.ws.root)) if x.get("returns") == "redline"], w.redline_page.rows)

# the markups into a copy of our own Word file, in the same work
res = mp.into_word(pdf=REVIEW, docx=MINE); pump()
check("Put a PDF's comments into my Word file: the dated copy is kept in the same work's Redlines folder", res and res["comments"]
      and w.effort_name == NAME and os.path.dirname(res["path"]) == red() and len(copies(red())) == 2, (res and res.get("path"), w.effort_name))
with open(MINE, "rb") as fh:
    check("... our Word file is not changed or moved, and nothing new sits beside it", fh.read() == MINE_BYTES and sorted(os.listdir(loose)) == before_loose)
check("... no second document for the same PDF", len(lib_of().all) == 1, [x.get("name") for x in lib_of().all])
check("... the page lists both Word files, the new one picked", len(listed()) == 2 and mp.rows[mp.files.currentRow()][0] == res["path"],
      (listed(), mp.files.currentRow()))
check("... it says it came from our Word file", any("from Our Volume I.docx" in mp.files.item(r, 1).text() for r in range(mp.files.rowCount())))
w.go("tools"); pump()
rows = [w.tools_page.qw_list.item(i).text() for i in range(w.tools_page.qw_list.count())]
check("... Recent work lists it", len(rows) == 1 and rows[0].startswith(NAME), rows)

# ---- Move to an effort...: a new effort
dlg = QV.MoveDialog(w, NAME, QV.holds(w))
check("Move to an effort says what moves: the PDF and its two Word files", "1 document, 2 Word files" in dlg.what.text(), dlg.what.text())
dlg.close()
SAVED = os.path.join(tmp, "Proposals"); os.makedirs(SAVED)
home_folder = os.path.dirname((w.efforts.get(NAME) or {}).get("path", ""))
toasts.clear()
check("Move: Kestrel is an effort now", QV.ask_move(w, NAME, ("Kestrel", SAVED)) == "Kestrel" and wait(lambda: w.effort_name == "Kestrel")
      and not QH.is_quick(w.efforts, "Kestrel"), (w.effort_name, msgs[-3:]))
pump()
kred = red()
lib = lib_of(); d = lib.all[0] if lib.all else {}
check("... Documents holds the reviewer's PDF, still one of our drafts", len(lib.all) == 1 and d.get("category") == "ours" and lib.returns_of(d) == [],
      [(x.get("category"), lib.returns_of(x)) for x in lib.all])
check("... its Redlines folder holds both Word files, each with its list of markups", len(copies(kred)) == 2
      and os.path.normcase(kred).startswith(os.path.normcase(SAVED))
      and all((RC.sidecar(os.path.join(kred, f)) or {}).get("markups") and (RC.sidecar(os.path.join(kred, f)) or {}).get("comments") for f in copies(kred)),
      copies(kred))
check("... Reviewer markups opens on the work: no page looks empty", w.stack.currentWidget() is w.markups_page and len(listed()) == 2 and mp.marks.rowCount() >= 3,
      (type(w.stack.currentWidget()).__name__, listed()))
check("... the notice says what moved", any("Kestrel" in t and "1 document, 2 Word files" in t for t in toasts), toasts)
check("... the quick work's own folder is gone", not os.path.isdir(home_folder) and QH.names(w.efforts) == [], home_folder)

# ---- with an effort open: the tool works in that effort
asked.clear()
w.go("markups"); pump()
out2 = mp.from_pdf(SECOND); pump()
check("an effort open: the tool works in it, with nothing asked and no quick work made", out2 and w.effort_name == "Kestrel" and asked == []
      and QH.names(w.efforts) == [] and os.path.dirname(out2) == red(), (out2, w.effort_name, asked))
check("... a second reviewer's PDF with the same words is a document of its own, one of our drafts; the page lists three",
      len(lib_of().all) == 2 and all(x.get("category") == "ours" for x in lib_of().all) and len(listed()) == 3,
      ([x.get("name") for x in lib_of().all], listed()))

# ---- Move to an effort...: into an effort that exists, which has a Redlining Word file of its own
w.close_effort(); pump()
w.go("markups"); pump()
mp.from_pdf(REVIEW); pump()
H2 = w.effort_name
check("new quick work for the PDF again", QH.is_quick(w.efforts, H2) and H2 == NAME and len(copies(red())) == 1, (H2, msgs[-2:]))
toasts.clear()
got = QV.ask_move(w, H2, {"into": "Kestrel"})
check("Move into Kestrel: the window is in Kestrel", got == "Kestrel" and wait(lambda: w.effort_name == "Kestrel"), (got, msgs[-3:]))
pump()
check("... the same PDF is used: no second document", len(lib_of().all) == 2, [x.get("name") for x in lib_of().all])
check("... the Word file of today's name the effort already had stays the effort's", len(copies(red())) == 3, copies(red()))
check("... Reviewer markups opens on the work", w.stack.currentWidget() is w.markups_page and len(listed()) == 3, (type(w.stack.currentWidget()).__name__, listed()))

# a Redlining Word file in a quick work: the move opens Redlining, as in 4.106.0
w.close_effort(); pump()
w.go("tools"); pump()
w.tools_page.files_in([THIRD], use="redline"); pump()
H3 = w.effort_name
QV.ask_move(w, H3, {"into": "Kestrel"}); wait(lambda: w.effort_name == "Kestrel"); pump()
check("a move of Make a Word file from a PDF's work still opens Redlining", w.stack.currentWidget() is w.redline_page, type(w.stack.currentWidget()).__name__)
w.go("markups"); pump()
check("... and Reviewer markups does not list Redlining's Word file", len(listed()) == 3, listed())

QDialog.exec = _exec
w.close()
print(f"QT MARKUPS KEEP 41070 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
