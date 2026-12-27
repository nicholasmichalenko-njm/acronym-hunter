"""4.108.0 offscreen: Quick tools work into an effort, sixth step: the Submission Check on one file. Before, Quick tools'
Submission Check opened Acronyms in the volumes, greyed out with no effort open, and the menu entry showed the no-effort
page. Now, with no effort open, the Word file you will submit is checked at once with nothing asked and kept as quick work
under its own name: the report shows only what the file alone can tell (page limits, format rules, structure, leftovers,
markings, files), not the deliverables, the whole effort, the outline, the template, the compliance matrix or the acronym
list. Move to an effort... carries the volume, its PDF and the last report, into a new effort and into one that exists,
and Submission Check there opens on them. With an effort open the file joins that effort's volumes. The Word file is only
read. Fictional (Kestrel, Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import hangguard
hangguard.arm("QT QUICK CHECK 41080")
import app_gui as A
import docversions as DV, docxw, finalcheck as FC, quickhomes as QH
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import toolshome as TH
from skqt.mainwin import MainWindow
from pdfmake import make_pdf  # noqa: E402

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
loose = os.path.join(tmp, "loose"); os.makedirs(loose)


def volume(name, head, text):
    d = docxw.Doc(); d.heading(head, 1); d.para(text); d.para("See Figure 2.")
    p = os.path.join(loose, name); d.save(p)
    return p


V1 = volume("Kestrel Volume I Technical.docx", "1 Technical Approach", "The Kestrel bus carries the payload.")
V2 = volume("Kestrel Volume II Management.docx", "1 Management Approach", "The team meets weekly.")
V3 = volume("Heron Volume III Cost.docx", "1 Cost Approach", "The cost is fixed.")
P1 = os.path.join(loose, "Kestrel Volume I Technical.pdf")
make_pdf(P1, [["Kestrel Volume I", "This proposal includes data that shall not be disclosed outside the Government"],
              ["1 Technical Approach", "Use or disclosure of data contained on this sheet is subject to the restriction."]])
P3 = os.path.join(loose, "Heron Volume III Cost.pdf")
make_pdf(P3, [["Heron Volume III"], ["1 Cost Approach"]])
P1B = os.path.join(loose, "Kestrel Volume I other.pdf")
make_pdf(P1B, [["Another PDF"]])
with open(V1, "rb") as fh:
    V1_BYTES = fh.read()
before_loose = sorted(os.listdir(loose))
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
fp = w.finalcheck_page
vols = lambda: [v["docx"] for v in fp.volumes()]                       # noqa: E731
secs = lambda reps: {x["section"] for r in reps for x in r["lines"]}    # noqa: E731
ONE = {"Page limits", "Format rules", "Structure", "PDF against Word", "Leftovers", "Markings", "Files"}

# ---- the tool
check("Quick tools' Submission Check is a tool on a file: choose the Word file, then it is checked",
      TH.TOOLS["qa"][0] == "Submission Check" and TH.TOOLS["qa"][2] == "file" and TH.FILE_USE.get("qa") == "subcheck")
check("... a dropped Word file can be checked this way, a PDF cannot", "subcheck" in dict(TH.uses_for([V1])) and "subcheck" not in dict(TH.uses_for([P1])),
      TH.uses_for([V1]))
check("what quick work holds, in words, counts volumes", QH.holds_text(0, volumes=1) == "1 volume" and QH.holds_text(1, volumes=2) == "1 document, 2 volumes"
      and QH.holds_text(1) == "1 document" and QH.holds_text(0) == "nothing yet", (QH.holds_text(0, volumes=1), QH.holds_text(1, volumes=2)))

# ---- no effort open: nothing asked, kept as quick work, checked at once
w.go("tools"); pump()
w.tools_page.open("qa", paths=[V1]); pump()
NAME = "Kestrel Volume I Technical"
check("no effort open: the Word file is kept as quick work under its own name", w.ws is not None and w.effort_name == NAME
      and QH.is_quick(w.efforts, NAME), (w.ws is not None and w.effort_name, msgs[-3:]))
check("... nothing was asked", asked == [], asked)
check("... Submission Check is open on it, not the page that says no effort is open", w.stack.currentWidget() is fp and vols() == [V1]
      and w.page_title.text() == "Submit", (type(w.stack.currentWidget()).__name__, vols()))   # MP1: Submit's Submission Check tab
check("... it was checked at once: one report, for the volume", len(fp.reports) == 1 and fp.reports[0]["docx"] == V1, [r.get("volume") for r in fp.reports])
check("... the report shows only what the file alone can tell: no compliance, acronyms, outline or template",
      fp.reports and secs(fp.reports) <= ONE and {"Leftovers", "Structure", "Markings"} <= secs(fp.reports), secs(fp.reports))
check("... and no deliverables or whole-effort part", not any(r.get("lead") or r.get("whole") for r in fp.reports))
check("... a line under the report says what comes once it is in an effort", fp.quickline.isVisibleTo(w)
      and "effort" in fp.quickline.text() and "outline" in fp.quickline.text(), fp.quickline.text())
check("... the last check is kept in the work", (w.ws.get("final_last") or {}).get("reports") and V1 in (w.ws.get("final_last") or {}).get("files", {}))
with open(V1, "rb") as fh:
    check("... the Word file is only read: not changed, nothing written beside it, not added to Documents",
          fh.read() == V1_BYTES and sorted(os.listdir(loose)) == before_loose and DV.Library(w.ws.p("documents")).load().all == [], os.listdir(loose))
st = w.unfiled_strip
check("... the line across the page reads Kept in: <name>, with Move to an effort...", st.isVisibleTo(w) and f"Kept in: {NAME}" in st.text.text(), st.text.text())

# the PDF, in the quick work
fp.set_pdf(P1, docx=V1); fp.check(); pump()
mk = [x for r in fp.reports for x in r["lines"] if x["section"] == "Markings"]
check("Set the PDF... works in the quick work, and the markings are read from it", mk and all(x["status"] != FC.NEEDPDF for x in mk)
      and secs(fp.reports) <= ONE, [(x["check"], x["status"]) for x in mk])
w.go("tools"); pump()
rows = [w.tools_page.qw_list.item(i).text() for i in range(w.tools_page.qw_list.count())]
check("... Recent work lists it, with its volume", len(rows) == 1 and rows[0].startswith(NAME) and "1 volume" in rows[0], rows)

# ---- Move to an effort...: a new effort
w.open_effort(NAME); pump()
dlg = QV.MoveDialog(w, NAME, QV.holds(w))
check("Move to an effort says what moves: one volume", "1 volume" in dlg.what.text(), dlg.what.text())
dlg.close()
SAVED = os.path.join(tmp, "Proposals"); os.makedirs(SAVED)
home_folder = os.path.dirname((w.efforts.get(NAME) or {}).get("path", ""))
toasts.clear()
check("Move: Kestrel is an effort now", QV.ask_move(w, NAME, ("Kestrel", SAVED)) == "Kestrel" and wait(lambda: w.effort_name == "Kestrel")
      and not QH.is_quick(w.efforts, "Kestrel"), (w.effort_name, msgs[-3:]))
pump()
check("... Submission Check opens on the volume, with its PDF: no page looks empty", w.stack.currentWidget() is fp and vols() == [V1]
      and fp.volumes()[0]["pdf"] == P1, (type(w.stack.currentWidget()).__name__, fp.volumes()))
check("... the last report came with it", len(fp.reports) == 1 and fp.reports[0]["docx"] == V1 and fp.asof.text().startswith("As of the last check"),
      (len(fp.reports), fp.asof.text()))
check("... the notice says what moved", any("Kestrel" in t and "1 volume" in t for t in toasts), toasts)
check("... the quick work's own folder is gone", not os.path.isdir(home_folder) and QH.names(w.efforts) == [], home_folder)
check("... in an effort the line under the report is not shown", not fp.quickline.isVisibleTo(w))
fp.check(); pump()
check("... Check now in the effort gives the whole report: the deliverables first, and compliance and acronyms per volume",
      any(r.get("lead") for r in fp.reports) and {"Compliance", "Acronyms"} <= secs(fp.reports), secs(fp.reports))

# ---- with an effort open: the file joins that effort's volumes
asked.clear()
w.go("tools"); pump()
w.tools_page.open("qa", paths=[V2]); pump()
check("an effort open: the file joins its volumes, with nothing asked and no quick work made", w.effort_name == "Kestrel" and asked == []
      and QH.names(w.efforts) == [] and vols() == [V1, V2] and w.stack.currentWidget() is fp, (w.effort_name, asked, vols()))
check("... and both are checked, as in any effort", sum(1 for r in fp.reports if not r.get("lead") and not r.get("whole")) == 2)

# ---- Move to an effort...: into an effort that exists
w.close_effort(); pump()
w.tools_page.open("qa", paths=[V3]); pump()
H2 = w.effort_name
check("new quick work for another file", QH.is_quick(w.efforts, H2) and vols() == [V3], (H2, vols()))
fp.set_pdf(P3, docx=V3)
fp.add_volumes([V1]); pump()
check("... More > Add volumes... on the page adds a second file to the same quick work", w.effort_name == H2 and sorted(vols()) == sorted([V1, V3]), (w.effort_name, vols()))
fp.set_pdf(P1B, docx=V1); fp.check(); pump()
toasts.clear()
got = QV.ask_move(w, H2, {"into": "Kestrel"})
check("Move into Kestrel: the window is in Kestrel", got == "Kestrel" and wait(lambda: w.effort_name == "Kestrel"), (got, msgs[-3:]))
pump()
v = {x["docx"]: x for x in fp.volumes()}
check("... Kestrel's volumes gain the new one with its PDF; the one it had keeps its own PDF", sorted(v) == sorted([V1, V2, V3])
      and v[V3]["pdf"] == P3 and v[V1]["pdf"] == P1, {k: x["pdf"] for k, x in v.items()})
reps = {r.get("docx") for r in fp.reports if not r.get("lead") and not r.get("whole")}
check("... the last report holds the new volume's report beside the effort's own", {V1, V2, V3} <= reps, reps)
check("... Submission Check opens on it", w.stack.currentWidget() is fp, type(w.stack.currentWidget()).__name__)
check("... the notice says what moved", any("Kestrel" in t and "2 volumes" in t for t in toasts), toasts)

QDialog.exec = _exec
w.close()
print(f"QT QUICK CHECK 41080 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
