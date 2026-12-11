"""4.143.0 (TP2 of claude/stationkeeper-acronyms-direction.md; Nicholas 2026-12-06 23:01 MT: "Two buttons for exporting
the list ... Way too many things to pick"), offscreen: Acronyms > The list has one main button, Export the list..., one
window for every export; Import a list... with a volume's Word list as a choice; the term's commands on its row; More holds
Volumes..., Open in Excel and Activity; New in the last scan is a Show choice; the workbook is read again when it changed.
Fictional content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrlistbar as LB

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel")
L.add_or_update("KGS", Definition="Kestrel Ground Station", Status="In the list")
L.add_or_update("KMT", Definition="MULTIPLE (2 meanings) - Choose: Kestrel Main Tower OR Kestrel Mast", Status="In the list")
L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
w.go("acrlist"); app.processEvents()
lp = w.acrlist_page
bar = lp.bar
check("4.169.0 (NT5a, his pick T25): one main button, Export the list...; the bar is it, Add a term and Open in Excel", bar.main is lp.b_export
      and [b.text() for b in bar.commands] == ["Export the list...", "Add a term", "Open in Excel"], [b.text() for b in bar.commands])
more = [a.text() for a in bar.more_menu.actions() if a.text()]
check("... no More: Import a list and Activity are gone, Lists... and Volumes... are in Export the list..., Which meaning wins... in Finding rules", more == [], more)
check("no Export menu: every export is in the one window", not [a.text() for a in bar.export_menu.actions()])
check("gone: In our drafts, Reload, Check first use, Flags (Excel)", all(bar.action(x) is None for x in
      ("In our drafts", "Reload", "Check first use...", "Flags (Excel)...", "New in the last scan")))
check("the term's commands are on its row", [t for t, _f in LB.row_actions(lp)] == list(LB.ROW))
dlg = LB.export_window(lp, run=False)
scopes = [b.property("scope") for b in dlg.group.buttons()]
check("Export the list...: the whole effort, one per volume, or both; only terms with a definition", scopes == ["whole", "volume", "both"]
      and lp.approved_only.parent() is dlg, scopes)
dlg.group.button(0).setChecked(True)
out = os.path.join(tmp, "out"); os.makedirs(out)
made = dlg.go(folder=out) or []
check("... Export writes the whole effort's list in Word and Excel", sorted(os.path.splitext(m)[1] for m in made) == [".docx", ".xlsx"], made)
import openpyxl
xl = [m for m in made if m.endswith(".xlsx")]
rows = {r[0]: r[1] for r in openpyxl.load_workbook(xl[0])["Acronym list"].iter_rows(min_row=2, values_only=True)} if xl else {}
check("... no meaning picked is blank (4.141.2)", rows.get("KMT") in (None, "") and rows.get("KGS") == "Kestrel Ground Station", rows)
from PySide6.QtWidgets import QPushButton as _QPB
texts = [b.text() for b in LB.export_window(lp, run=False).findChildren(_QPB)]
check("4.169.0 (his pick T24, \"Remove it\"): no Import a list window; Export the list... holds Lists... and Flags (Excel)... (4.174.0, DH5: Volumes... is gone)",
      not hasattr(LB, "import_window") and all(x in texts for x in ("Lists...", "Flags (Excel)...")) and "Volumes..." not in texts, texts)
check("New in the last scan is a Show choice", lp.f_status.findText("New in the last scan") >= 0)
L2 = lp.L
time.sleep(1.1)
L3 = E.EffortList(LIST, "Kestrel"); L3.add_or_update("KXR", Definition="Kestrel Relay", Status="In the list"); L3.save()
os.utime(LIST, None)
lp.refresh(); app.processEvents()
check("the workbook changed outside: The list reads it again when it shows (Reload is gone)", "KXR" in lp.L.rows, sorted(lp.L.rows))
w.close()
n = sum(checks)
print(f"QT LISTBAR 41430 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
