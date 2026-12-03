"""4.106.0 offscreen: Quick tools work into an effort, fourth step: Make a Word file from a PDF keeps its work (Nicholas
2026-12-02 23:09 MT: "In the work"). Before, the Word file was written beside the PDF and nothing was kept: no "Kept
in:", nothing in Documents, nothing for Move to an effort... to carry. Now, with no effort open, the PDF is kept as
quick work under its own name with nothing asked: it is in Documents, marked Redline to return, its Word file is in the
work's Redlines folder, and Redlining opens on it. Move to an effort... carries the PDF, the Word file and the tie
between them, into a new effort and into one that exists, and Redlining there opens on the work. With an effort open
the tool works in that effort. A document the effort already has is used, and its purpose is not changed.
Fictional (Kestrel, Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT QUICK WORD 41060")
import app_gui as A
import acrcarry as AC, deliverables as DL, docversions as DV, effortfolders as EF, effortrec as RR, pdfmini
import quickhomes as QH, redlinecopy as RC, redlineprep as RP
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def pdf(name, lines):
    p = os.path.join(loose, name)
    pdfmini.write(p, [lines], size=11)
    return p


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
loose = os.path.join(tmp, "loose"); os.makedirs(loose)
SOW = pdf("Kestrel_SOW-Rev_2.pdf", ["Statement of Work", "The contractor shall deliver a monthly status report.",
                                    "The contractor shall maintain the ground station."])
TERMS = pdf("Kestrel_Model_Contract.pdf", ["Model Contract", "The contractor shall accept the terms below.", "Payment is made in thirty days."])
SECL = pdf("Kestrel_Section_L.pdf", ["Section L", "Offerors shall submit three volumes.", "Volume I shall not exceed ten pages."])
ANNEX = pdf("Kestrel_SOW_Annex.pdf", ["Annex", "The contractor shall staff the antenna site.", "Site visits are held each quarter."])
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
tp = w.tools_page
lib_of = lambda: DV.Library(w.ws.p("documents")).load()        # noqa: E731
red = lambda: EF.folder(w.effort_path, "redlines", make=False)  # noqa: E731
copies = lambda folder: [f for f in (os.listdir(folder) if folder and os.path.isdir(folder) else []) if f.endswith(".docx")]   # noqa: E731
tiles = lambda: [x for x in DL.items(RR.Record(w.ws.root)) if x.get("returns") == "redline"]     # noqa: E731

# ---- no effort open: nothing asked, kept as quick work
w.go("tools"); pump()
got = tp.files_in([SOW], use="redline"); pump()
NAME = "Kestrel SOW Rev 2"
check("Make a Word file from a PDF, nothing open: the work is kept under the file's own name", got == "redline" and w.ws is not None
      and w.effort_name == NAME and QH.is_quick(w.efforts, NAME), (got, w.effort_name, msgs[-3:]))
check("... nothing was asked", asked == [], asked)
lib = lib_of() if w.ws is not None else None
d = lib.all[0] if lib is not None and lib.all else {}
check("... the PDF is in Documents, once, and its Purpose reads Redline to return", lib is not None and len(lib.all) == 1
      and lib.marks_of(d) == ["Redline to return"], lib and [(x.get("name"), lib.marks_of(x)) for x in lib.all])
made = copies(red()) if w.ws is not None else []
out = os.path.join(red(), made[0]) if made else ""
check("... the Word file is in the work's Redlines folder, not beside the PDF", len(made) == 1 and " - redline copy - " in made[0]
      and not copies(loose) and os.path.normcase(red()).startswith(os.path.normcase(QH.quick_dir(A.DATA_DIR))), (made, os.listdir(loose)))
src = os.path.basename(lib.path_of(d["versions"][-1])) if d else ""
check("... whole, and its sidecar names the document in Documents", out and __import__("zipfile").is_zipfile(out)
      and (RC.sidecar(out) or {}).get("source") == src and len((RC.sidecar(out) or {}).get("paragraphs") or []) >= 2, (src, RC.sidecar(out) if out else None))
rp = w.redline_page
check("... Redlining is open on it: one row, prepared, selected", w.stack.currentWidget() is rp and len(rp.rows) == 1
      and rp.table.currentRow() == 0 and rp.table.item(0, 2).text().startswith("Prepared "), rp.rows and rp.table.item(0, 2).text())
st = w.unfiled_strip
check("... the line across the page reads Kept in: <name>, with Move to an effort...", st.isVisibleTo(w) and f"Kept in: {NAME}" in st.text.text()
      and st.move.isVisibleTo(w) and st.move.text() == "Move to an effort...", st.text.text())
check("... the notice says it was prepared", any(t.startswith("Prepared:") for t in toasts), toasts)
check("... Deliverables has its Redline We Return", w.ws is not None and len(tiles()) == 1 and tiles()[0].get("doc_id") == d.get("id"), w.ws and tiles())
w.go("tools"); pump()
rows = [tp.qw_list.item(i).text() for i in range(tp.qw_list.count())]
check("... Recent work on Quick tools lists it", tp.qw_card.isVisibleTo(w) and len(rows) == 1 and rows[0].startswith(NAME) and "1 document" in rows[0], rows)
check("what the work holds, in words", QH.holds_text(1, copies=1) == "1 document, 1 Word file" and QH.holds_text(2, 3, 5, copies=2).endswith(", 2 Word files")
      and QH.holds_text(1) == "1 document" and QH.holds_text(0) == "nothing yet", (QH.holds_text(1, copies=1), QH.holds_text(2, 3, 5, copies=2)))

# ---- Move to an effort...: a new effort
dlg = QV.MoveDialog(w, NAME, QV.holds(w))
check("Move to an effort says what moves: the document and its Word file", "1 document, 1 Word file" in dlg.what.text(), dlg.what.text())
dlg.close()
SAVED = os.path.join(tmp, "Proposals"); os.makedirs(SAVED)
home_folder = os.path.dirname((w.efforts.get(NAME) or {}).get("path", ""))
toasts.clear()
check("Move: Kestrel is an effort now", QV.ask_move(w, NAME, ("Kestrel", SAVED)) == "Kestrel" and wait(lambda: w.effort_name == "Kestrel")
      and not QH.is_quick(w.efforts, "Kestrel"), (w.effort_name, msgs[-3:]))
pump()
kred = red()
check("... its Redlines folder holds the Word file and its sidecar", len(copies(kred)) == 1 and os.path.normcase(kred).startswith(os.path.normcase(SAVED))
      and (RC.sidecar(os.path.join(kred, copies(kred)[0])) or {}).get("source") == src, (kred, copies(kred)))
lib = lib_of(); d = lib.all[0] if lib.all else {}
check("... Documents holds the PDF, still Redline to return", len(lib.all) == 1 and lib.marks_of(d) == ["Redline to return"], [lib.marks_of(x) for x in lib.all])
check("... Redlining opens on the work, prepared: no page looks empty", w.stack.currentWidget() is w.redline_page and len(w.redline_page.rows) == 1
      and RP.state(kred, w.redline_page.rows[0][2])["copy"] != "", (type(w.stack.currentWidget()).__name__, w.redline_page.rows))
check("... the notice says what moved", any("Kestrel" in t and "1 document, 1 Word file" in t for t in toasts), toasts)
check("... the quick work's own folder is gone, and a copy of it is in the effort's backups", not os.path.isdir(home_folder)
      and any(f.startswith("Quick work before it became") for f in os.listdir(os.path.join(w.ws.root, "backups"))), home_folder)
check("... nothing is waiting under Recent work", QH.names(w.efforts) == [])

# ---- with an effort open: the tool works in that effort
asked.clear(); toasts.clear()
w.go("tools"); pump()
got = tp.open("redline", paths=[TERMS]); pump()
lib = lib_of()
t_doc = next((x for x in lib.all if "Model" in (x.get("name") or "") or "Model" in str((x.get("versions") or [{}])[-1].get("file"))), {})
check("an effort open: the tool works in it, with nothing asked and no quick work made", got == "redline" and w.effort_name == "Kestrel"
      and asked == [] and QH.names(w.efforts) == [], (got, w.effort_name, asked))
check("... the PDF joins the effort's Documents as Redline to return, and its Word file its Redlines folder", len(lib.all) == 2
      and lib.marks_of(t_doc) == ["Redline to return"] and len(copies(red())) == 2 and not copies(loose), ([lib.marks_of(x) for x in lib.all], copies(red())))
check("... Redlining lists both, on the new one", w.stack.currentWidget() is w.redline_page and len(w.redline_page.rows) == 2
      and (w.redline_page._row() or [None])[0] == t_doc.get("id"), w.redline_page.rows)
check("... and the line across the page is not shown in an effort", not w.unfiled_strip.isVisibleTo(w))
tp.open("redline", paths=[TERMS]); pump()
check("the same file again: no second document, and still one Word file of it", len(lib_of().all) == 2 and len(copies(red())) == 2, copies(red()))

# a customer document the effort is shredding keeps its purpose
AC.add_documents(dict(w.efforts.get("Kestrel")), [SECL], what="customer")
w.go("library"); pump()
lib = lib_of()
l_doc = next((x for x in lib.all if "Section" in (x.get("name") or "")), {})
before = lib.role_of(l_doc) if l_doc else ""
tp.open("redline", paths=[SECL]); pump()
lib = lib_of(); l_doc = lib.doc(l_doc.get("id")) or {}
check("a document the effort already has is used: no copy of it, and it stays a Customer document", len(lib.all) == 3 and before == "matrix"
      and lib.role_of(l_doc) == "matrix" and lib.marks_of(l_doc) == ["Customer document", "Redline to return"], (before, lib.marks_of(l_doc), len(lib.all)))
check("... its Word file is made all the same", len(copies(red())) == 3 and len(w.redline_page.rows) == 3, copies(red()))

# ---- Move to an effort...: into an effort that exists
w.close_effort(); pump()
w.go("tools"); pump()
tp.files_in([ANNEX], use="redline"); pump()
H2 = w.effort_name
h2_folder = os.path.dirname((w.efforts.get(H2) or {}).get("path", ""))
check("new quick work for another PDF", QH.is_quick(w.efforts, H2) and H2 == "Kestrel SOW Annex" and len(copies(red())) == 1, (H2, msgs[-2:]))
toasts.clear()
got = QV.ask_move(w, H2, {"into": "Kestrel"})
check("Move into Kestrel: the window is in Kestrel", got == "Kestrel" and wait(lambda: w.effort_name == "Kestrel"), (got, msgs[-3:]))
pump()
lib = lib_of()
a_doc = next((x for x in lib.all if "Annex" in (x.get("name") or "")), {})
check("... Kestrel's Documents gained the annex, marked Redline to return", len(lib.all) == 4 and lib.marks_of(a_doc) == ["Redline to return"],
      [(x.get("name"), lib.marks_of(x)) for x in lib.all])
a_copy = [f for f in copies(red()) if f.startswith("Kestrel_SOW_Annex")]
check("... its Redlines folder gained the annex's Word file and sidecar, beside its own three", len(copies(red())) == 4 and len(a_copy) == 1
      and (RC.sidecar(os.path.join(red(), a_copy[0])) or {}).get("source") == os.path.basename(lib.path_of(a_doc["versions"][-1])), copies(red()))
check("... Redlining opens on it, prepared", w.stack.currentWidget() is w.redline_page and len(w.redline_page.rows) == 4
      and (w.redline_page._row() or [None])[0] == a_doc.get("id") and RP.state(red(), lib.path_of(a_doc["versions"][-1]))["copy"] != "",
      (type(w.stack.currentWidget()).__name__, w.redline_page._row()))
check("... Deliverables has a Redline We Return for it", any(x.get("doc_id") == a_doc.get("id") for x in tiles()), tiles())
check("... the notice says what moved", any("Kestrel" in t and "1 document, 1 Word file" in t for t in toasts), toasts)
check("... the quick work is gone, with a copy in Kestrel's backups", not os.path.isdir(h2_folder) and QH.names(w.efforts) == []
      and any(f.startswith("Quick work before it moved into") for f in os.listdir(os.path.join(w.ws.root, "backups"))))

# the same document a second time: used, not copied; the effort's own Word file stays
w.close_effort(); pump()
w.go("tools"); pump()
tp.files_in([ANNEX], use="redline"); pump()
H3 = w.effort_name
QV.ask_move(w, H3, {"into": "Kestrel"}); wait(lambda: w.effort_name == "Kestrel"); pump()
check("the same PDF moved in again: no second document and no second Word file", len(lib_of().all) == 4 and len(copies(red())) == 4, copies(red()))

# ---- the words
from skqt import toolshome as TH
use = dict((k, t) for k, t, _e in TH.USES)["redline"]
check("the tool no longer says its Word file is beside the PDF", "beside" not in use and "Word file" in use, use)
QDialog.exec = _exec
w.close()
print(f"QT QUICK WORD 41060 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
