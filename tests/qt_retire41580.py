"""4.158.0 (QT2, claude/stationkeeper-acronyms-direction.md; his card of 2026-12-07, "Retire it, after programs get
Acronyms"): Quick tools retires. It is not in the menu, the switcher or Ctrl+K; the zones are four. The top bar's Tools
menu holds Make a Word file from a PDF, Full Text, Reviewer markups and What changed (Themes and Shred accuracy under a
line). Check a Draft and Submission Check of a file are buttons on Drafts, and on a program's Documents (More, only while
a program is open). Work kept from Quick tools is offered once at start with Save to an effort.... Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
A.CONFIG_DIR = os.path.join(A.DATA_DIR, "config"); os.makedirs(A.CONFIG_DIR, exist_ok=True)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DB_FILE = os.path.join(tmp, "db.csv")
import quickhomes as QH, docxw, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, programsview as PV, toolsmenu as TMN, onefile as OF, quickoffer as QO, quickview as QV
from skqt import mainwin as MW, helpcenter as HC
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); D.apply(app)
w = MainWindow(app, A.CONFIG_DIR, A.APP_VERSION); w.resize(1500, 950); w.show()


def pump():
    for _ in range(5):
        app.processEvents(); time.sleep(0.01)


check("Quick tools is not in the menu or the switcher; the zones are four", "tools" not in w.step_btns
      and "tools" not in dict(MW.SWITCHER) and [g for g, _i in MW.RAIL] == ["Effort", MW.FORMATTING, "Settings"]
      and set(MW.STEP_KEYS) >= {"home", "library", "assign", "matrix", "setups", "drafts", "finalcheck"})
check("... nor in Ctrl+K", not HC.page_now(w, "tools"))
check("the top bar's Tools menu: the four loose-file tools, then Themes, Shred accuracy and (4.272.0) Training library",
      TMN.labels(w) == ["Make a Word file from a PDF...", "Full Text...", "Reviewer markups", "What changed", "Themes",
                        "Shred accuracy", "Training library"] and w.tools_btn.isVisibleTo(w), TMN.labels(w))
check("Themes, Accuracy and Check a Draft light Shred and Drafts", MW.RAIL_OF["sort"] == "assign"
      and MW.RAIL_OF["shredacc"] == "assign" and MW.RAIL_OF["audit"] == "drafts")
TMN.run(w, "compare"); pump()
check("What changed opens from Tools", w.stack.currentWidget() is w.pages["compare"])
base = os.path.join(A.DATA_DIR, "Efforts")
w.efforts_page.add_effort({"name": "Kestrel", "path": os.path.join(base, "Kestrel", "Kestrel_Effort_List.xlsx")}); pump()
w.go("drafts"); pump()
dp = w.stack.currentWidget()
labels = dp.bar.labels() if hasattr(dp, "bar") else []
check("Drafts has Check a Draft and Submission Check of a file", "Check a Draft" in labels
      and "Submission Check of a file..." in labels and len(dp.bar.visible_commands()) <= 5, labels)
d = docxw.Doc(); d.heading("Kestrel Technical Volume", 1); d.rich([("The KRI records each pass.", None)])
p = os.path.join(tmp, "Kestrel_Volume.docx"); d.save(p)
OF.check_draft(w, [p]); pump()
check("Check a Draft opens with the file", w.stack.currentWidget() is w.audit_page)
lp = w.library_page
w.go("library"); pump()
check("an effort's Documents does not show the two (they are Drafts')", not lp.b_check.isVisibleTo(w) and not lp.b_submit.isVisibleTo(w))
PV.new_program(w, "Osprey Fleet"); pump()
w.go("library"); pump()
check("a program's Documents shows Check a Draft... and Submission Check of a file... under More",
      not lp.b_check.isHidden() and not lp.b_submit.isHidden() and lp.b_check.text() == OF.CHECK and lp.b_submit.text() == OF.SUBMIT)   # 4.170.0 (DH1): buttons on the row; Documents has no More
# work kept from Quick tools before: offered once
w.close_effort(); pump()
got = QV.start(w, [p]); pump()
quick = w.effort_name
w.close_effort(); pump()
check("work kept under a file's name is due for the offer", got and QH.is_quick(w.efforts, quick) and QO.due(w.efforts) == [quick])
check("the offer lists it once; left where it is, it is not offered again", QO.offer_at_start(w, answer={}) == [quick]
      and QO.due(w.efforts) == [] and QO.offer_at_start(w, answer={}) == [] and QH.is_quick(w.efforts, quick))
dlg = QO.OfferDialog(w, [quick])
check("the window names it with Save to an effort... and Done", dlg.list.count() == 1 and dlg.save_btn.text() == QO.SAVE)
dlg.close()
n = sum(checks)
print(f"QT RETIRE 41580 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
