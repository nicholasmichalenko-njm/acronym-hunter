"""4.91.0 the Submission Check opens on the report, offscreen: with no volume, one sentence and one button; one main
button (Check now) with Add volumes and Export under More; the two older pages are not tabs, a line of the report opens
them and the Report tab goes back; a volume with no PDF says Needs the PDF; the whole effort's lines lead (the RFP's
written rules, the package folder); a section with nothing to fix is closed and says so, as of the last check; the last
check is kept in the effort and a volume saved since is named. SK_SHOT_DIR saves the offscreen pictures. Fictional content."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import hangguard
import effortrec as RR, excerpts as EX, docxw, finalcheck as FC
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt import mainwin as MW
sys.path.insert(0, HERE)
from pdfmake import make_pdf, PAGES   # noqa: E402

checks = []
SHOT = os.environ.get("SK_SHOT_DIR")


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def shot(name):
    if SHOT:
        w.toaster.hide()                          # the "effort is ready" note is not part of the page
        for _ in range(5):
            app.processEvents()
        w.grab().save(os.path.join(SHOT, name))


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Kestrel"); f.saved.choose(tmp); f.create(); app.processEvents()
fp = w.finalcheck_page

# ---- the entry opens on the report; nothing to list yet
w.rail_go("finalcheck"); app.processEvents()
check("the entry opens on the report; MP1: Submit's tabs are Deliverables, Submission Check, After Submission",
      w.stack.currentWidget() is fp and w._tab_keys == ["deliverables", "finalcheck", "postsub"] and w.page_title.text() == "Submit")
check("no volume yet: one sentence and one button, nothing else", fp.none.isVisibleTo(w) and not any(x.isVisibleTo(w) for x in (fp.top, fp.vcard, fp.rcard)))
shot("sc_1_no_volumes_yet.png")

# ---- two volumes, one with its PDF
d1 = docxw.Doc(); d1.heading("1 Technical Approach", 1); d1.para("The Kestrel bus carries the payload. KESTREL PROPRIETARY."); d1.para("See Figure 2.")
v1 = os.path.join(tmp, "Volume I Technical.docx"); d1.save(v1)
d2 = docxw.Doc(); d2.heading("1 Management Approach", 1); d2.para("The team meets weekly.")
v2 = os.path.join(tmp, "Volume II Management.docx"); d2.save(v2)
pkg = os.path.join(tmp, "package"); os.makedirs(pkg)
pdf = make_pdf(os.path.join(pkg, "Volume I Technical.pdf"), PAGES)
fp.add_volumes([v1, v2]); app.processEvents()
check("with volumes: the bar, the volumes and the report show; the sentence is gone",
      not fp.none.isVisibleTo(w) and all(x.isVisibleTo(w) for x in (fp.top, fp.vcard, fp.rcard)) and fp.vols.rowCount() == 2)
check("one main button, Check now, alone on the bar (4.355.0: no Keywords...); Add volumes and Export are under More", fp.bar.main.text() == "Check now"
      and [b.text() for b in fp.bar.visible_commands()] == ["Check now"]
      and [a.text() for a in fp.bar.more_menu.actions()] == ["Add volumes...", "Export the report..."] and not fp.bar.b_export.isVisibleTo(w))
check("not checked yet says so", fp.asof.text() == "Not checked yet." and fp.tree.topLevelItemCount() == 0)
fp.set_pdf(pdf, v1)
rec = RR.Record(w.ws.root)
a = {"id": "L.4-01", "file": "Section_L.pdf", "page": 9, "section": "L.4", "section_title": "Format"}
EX.add(rec, "format", [EX.part_of(dict(a, text='Mark each page "KESTREL PROPRIETARY".'))])
EX.add(rec, "format", [EX.part_of(dict(a, id="L.4-02", text="Pages shall be numbered consecutively within each volume."))])
w.ws.set("final_dir", pkg)

got = fp.check(); app.processEvents()
check("Check now: a report per volume, and the whole effort's", [r["volume"] for r in got] == ["Volume I Technical", "Volume II Management", FC.WHOLE, "Deliverables"])   # 4.92.0: and Deliverables
tops = [fp.tree.topLevelItem(i) for i in range(fp.tree.topLevelItemCount())]
check("Deliverables, then the whole effort, lead the report (4.92.0)", [t.text(0) for t in tops] == ["Deliverables", FC.WHOLE, "Volume I Technical", "Volume II Management"])
tops = tops[1:]                                              # the checks below are of 4.91.0's parts
whole = {tops[0].child(i).child(j).text(0): tops[0].child(i).child(j) for i in range(tops[0].childCount()) for j in range(tops[0].child(i).childCount())}
wr = whole.get("The RFP's written rules")
check("the written rules are a line: the phrase missing from Volume II is a fail, and one rule waits for a person",
      wr is not None and wr.text(1) == FC.FAIL and "Volume II Management.docx" in wr.text(2) and "1 for a person to tick" in wr.text(2), wr.text(2) if wr else None)
check("... the report ticked nothing", not any(r["done"] for r in EX.written_rules(RR.Record(w.ws.root))))
check("the package folder is a line", "The package folder" in whole and whole["The package folder"].text(3) == "Checks in detail")
v2top = tops[2]
res = {v2top.child(i).text(0): v2top.child(i) for i in range(v2top.childCount())}
check("no PDF for Volume II: its PDF lines say Needs the PDF, and the volume has no fail from them",
      got[1]["counts"][FC.NEEDPDF] == 3 and "need the PDF" in res["Markings"].text(1) and fp.p_pdf.isVisibleTo(w) and fp.p_pdf.text() == "3 need the PDF")
clean = [s for t in tops for s in (t.child(i) for i in range(t.childCount())) if s.text(1) == "Nothing to fix, as of the last check"]
check("a section with nothing to fix is closed and says so; the others are open", clean and all(not s.isExpanded() for s in clean)
      and all(s.isExpanded() for t in tops for s in (t.child(i) for i in range(t.childCount())) if s not in clean))
texts = " ".join(it.text(c) for t in tops for it in [t] + [t.child(i) for i in range(t.childCount())] for c in (0, 1, 2))
check("nothing says done", "done" not in texts.lower() and "Final Check" not in texts)
check("as of the last check, today", fp.asof.text().startswith("As of the last check, today ") and "Changed since" not in fp.asof.text(), fp.asof.text())
shot("sc_2_the_report.png")

# ---- a line opens where it is fixed
lo = next(v2top.child(i).child(j) for i in range(v2top.childCount()) for j in range(v2top.child(i).childCount()) if v2top.child(i).text(0) == "Leftovers")
check("a line names where it is fixed", lo.text(3) == "Checks in detail")
fp.tree.itemDoubleClicked.emit(lo, 0); app.processEvents()
check("double-click opens it, as a tab after the report while it is open", w.stack.currentWidget() is w.checks_page
      and w._tab_keys == ["deliverables", "finalcheck", "checks", "postsub"] and w.page_tabs.tabText(2) == "Checks in detail"
      and w.page_title.text() == "Submit" and w.step_btns["deliverables"].isChecked())
shot("sc_3_a_line_opened.png")
w.page_tabs.setCurrentIndex(1); app.processEvents()
check("the Submission Check tab goes back, and the older page is not a tab again", w.stack.currentWidget() is fp and w._tab_keys == ["deliverables", "finalcheck", "postsub"])
ac = next(tops[1].child(i).child(0) for i in range(tops[1].childCount()) if tops[1].child(i).text(0) == "Acronyms")
check("a line with nowhere to go opens nothing", fp.open_line(next(v2top.child(i).child(0) for i in range(v2top.childCount()) if v2top.child(i).text(0) == "Markings")) is False)
w.go("qa"); app.processEvents()
check("Acronyms in the volumes opens the same way", w.stack.currentWidget() is w.qa_page and w._tab_keys == ["deliverables", "finalcheck", "qa", "postsub"]
      and w.page_tabs.tabText(2) == "Acronyms in the volumes")
w.go("finalcheck"); app.processEvents()

# ---- the last check is kept, and a volume saved since is named
last = w.ws.get("final_last")
check("the last check is kept in the effort", last and last["at"] and len(last["reports"]) == 4 and v2 in last["files"])
os.utime(v2, (time.time() + 120, time.time() + 120))
w.go("home"); w.go("finalcheck"); app.processEvents()
check("a volume saved since the check is named beside the counts", "Changed since: Volume II Management." in fp.asof.text(), fp.asof.text())
fp.reports = []; fp.last = None; fp.tree.clear()             # as after a restart
fp.refresh(); app.processEvents()
check("after a restart the last report is shown again, with when it ran", fp.tree.topLevelItemCount() == 4 and fp.asof.text().startswith("As of the last check"))
out = fp.export(os.path.join(tmp, "Submission Check.xlsx"))
ev = RR.Record(w.ws.root).events(kinds=["check"])
check("Export the report writes it and records it under today's name", os.path.isfile(out) and ev and ev[0]["text"].startswith("Submission Check: 2 volumes"), ev[:1])
from skqt.pagetitles import TITLES
check("no page is named Final Check or Final Checks", not any(t[0].startswith("Final Check") for t in TITLES.values())
      and not any(lbl.startswith("Final Check") for tabs in MW.TABS.values() for _k, lbl in tabs))
w.close()
print(f"QT SUBMISSION REPORT 4910 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
