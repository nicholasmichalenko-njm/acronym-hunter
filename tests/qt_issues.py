"""3.9.0 Issues and ideas, as 4.103.0 left it (rewritten at Nicholas's word of 2026-12-02: Note this takes its place).
The six-field window and its key are gone: Ctrl+Shift+I opens Walk notes. What stays is the store and the content guard
(issuelog), which Note this uses: a report with words from the open effort (its name, solicitation, a draft's file
name, an author's name, the customer) is still refused by the guard and the words to take out are named; a clean report
keeps content-free context; the text-only export checks every report again; an effort above CUI keeps no reports. The
reports already kept are brought into Walk notes as notes, their files left where they were (qt_notethis41030 holds
the rest of Note this)."""
import json, os, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import issuelog as IL
import effortfolders as EF
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
import roleaccess as _RA                                   # 3.13.0: Preview tools on for this team
for _k in _RA.PREVIEW:
    _RA.set_preview(cfg, _k, True)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("home"); app.processEvents()
f = w.home_page.start; f.name.setText("Osprey Lancer"); f.saved.choose(tmp)
f.create(); app.processEvents()
w.go("record"); app.processEvents(); w.record_page.client.setText("Space Systems Command")       # 4.79.0: set on Effort Settings
w.record_page.sol.setText("FA8810-26-R-0042"); w.record_page.save_details()
import authorlist as AL
al = AL.load(cfg); al.add("Dana Whitfield"); al.save()
vol = os.path.join(EF.folder(w.effort_path, "volumes"), "Kestrel Thermal Technical.docx")
shutil.copy2(os.path.join(HERE, "pefix", "data", "small.docx"), vol)
w.go("fixcopy"); app.processEvents()
import importlib.util
check("4.103.0: the Issues and ideas window is gone (no skqt.issueview, no Issue or idea button, no open_issues)",
      importlib.util.find_spec("skqt.issueview") is None and not hasattr(w, "issue_btn") and not hasattr(w, "open_issues"))
check("the top bar's button is still Quick note, with no menu under it", w.note_btn.menu() is None and w.note_btn.text() == "Quick note")
g = IL.guard_for(w, cfg)
for words, label in (("The Osprey Lancer effort fails", "effort name"), ("FA8810-26-R-0042 header is wrong", "solicitation"),
                     ("Kestrel Thermal Technical will not copy", "draft file name"), ("Dana Whitfield saw it", "author"),
                     ("Space Systems Command volume", "client")):
    try:
        IL.save({"type": "Bug", "title": "Copy step", "text": words}, g)
        why = ""
    except ValueError as e:
        why = str(e)
    check(f"the guard still refuses a report holding the {label}, and says what to take out", "Take these out" in why, why)
check("nothing was kept", IL.reports() == [])
p1 = IL.save({"type": "Bug", "importance": "High", "title": "Make the fixed copy stops on a large volume",
              "text": "Pressed Make the fixed copy with Update fields in Word on. The progress stayed at Updating fields for ten minutes.",
              "context": IL.context("fixcopy")}, g)
items = IL.reports()
r = items[0][1] if items else {}
check("a clean report is saved with content-free context", p1 and len(items) == 1 and r["type"] == "Bug" and r["importance"] == "High"
      and r["context"]["page"] == "fixcopy" and r["context"]["version"] == A.APP_VERSION and "time" in r["context"]
      and isinstance(r["context"]["recent_actions"], list), r)
IL.save({"type": "Idea", "feature": "Production Standards", "title": "Copy a profile from another",
         "text": "A button to start a new profile from any existing one.", "status": "Done"}, g)
check("a second report, marked done", sorted(x["status"] for _p, x in IL.reports()) == ["Done", "Open"] and len(IL.reports()) == 2)
z = os.path.join(tmp, "issues.zip")
n = IL.export(z, g, app_version=A.APP_VERSION)
names = zipfile.ZipFile(z).namelist() if os.path.isfile(z) else []
md = zipfile.ZipFile(z).read("REPORT.md").decode() if names else ""
check("the text-only export still writes every report", n == 2 and sorted(names) == ["REPORT.md", "reports.json"]
      and "Make the fixed copy stops" in md and "Copy a profile" in md, (n, names))
check("the export holds nothing from the effort", all(x not in md for x in ("Osprey", "Lancer", "FA8810", "Kestrel", "Whitfield")))
bad = os.path.join(IL.reports_dir(), "zz.json")
json.dump({"type": "Bug", "title": "Osprey Lancer note", "text": "", "context": {}}, open(bad, "w"))
z2 = os.path.join(tmp, "issues2.zip")
try:
    IL.export(z2, g, app_version=A.APP_VERSION); why = ""
except ValueError as e:
    why = str(e)
check("a report changed by hand to hold effort words stops that export", not os.path.exists(z2) and "Edit it first" in why, why)
os.remove(bad)
IL.remove(items[0][0])
check("delete a report", len(IL.reports()) == 1)
import walknotes as WN
d = w.open_notes(run=False)
got = [nn for _p, nn in WN.notes()]
check("4.103.0: Ctrl+Shift+I's window is Walk notes, and the report kept is in it as a note (Idea), its file left where it was",
      d.windowTitle() == "Walk notes" and len(got) == 1 and got[0]["kind"] == "Idea" and got[0]["text"].startswith("Copy a profile from another")
      and got[0]["from_report"] == os.path.basename(IL.reports()[0][0]) and d.table.rowCount() == 1, got)
import secure, sensitivity as S
secure.EFFORT_LEVEL = S.CUI + 1
try:
    IL.reports(); why = ""
except IL.Blocked as e:
    why = str(e)
d2 = w.open_notes(run=False)
check("an effort above CUI: no reports and no notes kept, and it says so", "not kept" in why and "not kept" in d2.msg.text(), d2.msg.text())
secure.EFFORT_LEVEL = S.CUI
w.go("settings"); app.processEvents()
from skqt import helpcenter as HC
card = HC.support_card(w)
check("Settings help card offers Walk notes... in its place", any(b.text() == "Walk notes..." for b in card.findChildren(type(w.note_btn)))
      and not any(b.text().startswith("Issues and ideas") for b in card.findChildren(type(w.note_btn))))
check("Ctrl+Shift+I is still listed, now for Walk notes", any(k == "Ctrl+Shift+I" and "Walk notes" in tx for _a, k, tx in HC.SHORTCUTS))
n = sum(checks)
print(f"QT ISSUES {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
