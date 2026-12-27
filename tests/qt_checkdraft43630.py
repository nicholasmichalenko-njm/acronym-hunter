"""4.363.0 (LU-2, item 288; his card 2026-12-27, "Yes, a tab under Drafts") offscreen: Check a Draft is a tab of Drafts. Its list
starts with the newest draft of each volume and nothing else; nothing is checked until Check is pressed; a file added by
hand stays. Making a fixed copy is one button there, and nothing shows it while it is off. Old links open the tab.
Readability starts on our newest draft, whatever customer's document he was on. Fictional (Heron)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import docversions as DV, docxw, effortfolders as EF, roleaccess as RA
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, docpicker as DP
from skqt.mainwin import MainWindow, TABS

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def docx(folder, name, lines):
    os.makedirs(folder, exist_ok=True); p = os.path.join(folder, name)
    d = docxw.Doc(); [d.para(x) for x in lines]; d.save(p); return p


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
LIST = os.path.join(tmp, "Efforts", "Heron", "Heron_Effort_List.xlsx")
w.settings_page.new_effort({"name": "Heron", "path": LIST, "first_use": "volume"}); app.processEvents()
w.go("library"); app.processEvents()
lib = w.library_page.lib
VOLS = EF.folder(LIST, "volumes")


def file(name, when, volume="", customer=False, doc_id=None):
    p = docx(VOLS, name, [f"Our crew operates station {name}."])
    L = DV.Library(lib.folder).load()
    d, _v = L.add(p, [{"x": name}], doc_id=doc_id, role="reference", category="customer" if customer else "ours", when=when)
    L2 = DV.Library(lib.folder).load()
    if not customer:
        L2.doc(d["id"]).update({"draft": True, "volume": volume}); L2.save()
    return p, d["id"]


SECL, cid = file("Heron Section L.docx", "2026-12-20T09:00", customer=True)
OLD1, _ = file("Heron Volume I Pink.docx", "2026-12-01T09:00", "Volume I")
NEW1, _ = file("Heron Volume I Red.docx", "2026-12-10T09:00", "Volume I")
VOL2, vid2 = file("Heron Volume II.docx", "2026-12-15T09:00", "Volume II")
LOOSE = docx(VOLS, "A Customer Form.docx", ["A form."])
HAND = docx(os.path.join(tmp, "Elsewhere"), "By Hand.docx", ["We will utilize the relay."])
base = lambda ps: [os.path.basename(p) for p in ps]

DP.carry(w, cid)                                           # he was on the customer's Section L, in Shred
w.go("drafts"); app.processEvents()
check("Check a Draft is a tab of Drafts, after Status", [k for k, _t in TABS["drafts"]][:2] == ["drafts", "audit"] and "audit" in w._tab_keys and "audit" not in TABS, w._tab_keys)
w.go("audit"); app.processEvents()
au = w.audit_page
check("it opens there, under Drafts", w.stack.currentWidget() is au and w._tab_keys[:2] == ["drafts", "audit"] and w.page_title.text() in ("Drafts", "Check a Draft"), w.page_title.text())
check("the list is the newest draft of each volume, and nothing else", sorted(base(au.paths())) == ["Heron Volume I Red.docx", "Heron Volume II.docx"], base(au.paths()))
check("nothing is checked until he presses the button", not au.results and au._work is None)
shown = lambda: [x.text() for x in au.findChildren(QPushButton) + au.findChildren(QLabel) if x.isVisible()]
check("the button says Check, and the page never says Audit", au.run_btn.text() == "Check" and not any("udit" in t for t in shown()), [t for t in shown() if "udit" in t])
au.add_files([HAND]); w.go("drafts"); w.go("audit"); app.processEvents()
check("a file added by hand stays listed", "By Hand.docx" in base(au.paths()), base(au.paths()))
au.run(wait=True); app.processEvents()
check("Check finds by area and rule", len(au.results) == 3 and au.found.columnCount() == 5 and "Nothing was changed" in au.status.text(), au.status.text())
heads = lambda: [au.found.horizontalHeaderItem(c).text() for c in range(au.found.columnCount()) if not au.found.isColumnHidden(c)]
check("off: no button, no column, and no word of a fixed copy", not au.fix_btn.isVisible() and heads() == ["Area", "Rule", "What", "Where"]
      and not any("ixed Copy" in t or "Fix a Copy" in t for t in shown() + [au.run_btn.toolTip()]), (heads(), [t for t in shown() if "opy" in t]))
import openpyxl
out = au.export(os.path.join(tmp, "out.xlsx"))
row = [c.value for c in openpyxl.load_workbook(out)["Findings"][1]]
check("... nor in the exported findings", "Fix a Copy" not in row and row[-1] == "Where", row)
w.go("drafts"); w.go("fixcopy"); app.processEvents()
check("an old link to Fix a Copy opens the tab, and no window while it is off", w.stack.currentWidget() is au and au.fix_window is None)
w.drafts_page.draft.clear(); w.drafts_page.draft.addItem("Volume II", VOL2)
w.go("drafts"); w.drafts_page.draft.setCurrentIndex(max(0, w.drafts_page.draft.findData(VOL2)))
want = w.drafts_page.draft.currentData()
w.drafts_page.check_drafts(); app.processEvents()
check("Status's button opens the tab with that draft picked", w.stack.currentWidget() is au and au.files.currentItem() is not None
      and os.path.basename(au.files.currentItem().data(0x0100)) == os.path.basename(want or ""), want)

RA.set_preview(cfg, "fixcopy", True); w.go("drafts"); w.go("audit"); app.processEvents()
au.show_findings(); app.processEvents()
check("on: Make a Fixed Copy, and what each finding's fix is", au.fix_btn.isVisible() and au.fix_btn.text() == "Make a Fixed Copy" and heads()[-1] == "Fix", heads())
au.files.setCurrentRow(base(au.paths()).index("Heron Volume II.docx"))
d = au.fixed_copy(modal=False); app.processEvents()
check("... opens on the draft picked, in a window", d.isVisible() and d.isAncestorOf(w.fixcopy_page) and os.path.basename(w.fixcopy_page.path) == "Heron Volume II.docx", w.fixcopy_page.path)
d.reject(); w.go("overview"); w.go("fixcopy"); app.processEvents()
check("on: the old link opens the window too", w.stack.currentWidget() is au and au.fix_window.isVisible())
au.fix_window.reject()

rd = w.readability_page
DP.carry(w, cid); rd._took = ""; rd.draft.clear(); w.go("readability"); app.processEvents()
check("Readability starts on our newest draft, not on the customer's document he was on", os.path.basename(rd.draft.currentData() or "") == "Heron Volume II.docx", rd.draft.currentData())
check("... the customer's is still on its list", any("Section L" in rd.draft.itemText(i) for i in range(rd.draft.count())))
check("... and nothing is read yet", not rd.stats)
w.profile = lambda: ("Capture", "")
check("Check a Draft is on for every role", all(RA.allowed(r, "audit") for r in RA.PROFILES))
check("the training library shows only to a role that was given it, and to Admin", not RA.allowed("Production", "training") and not RA.allowed(RA.PM, "training")
      and RA.allowed("Admin", "training") and RA.roles_for("training") == ["Admin"], RA.roles_for("training"))
RA.set_tools(cfg, "Production", RA.tools_of("Production") | {"training"})
check("... ticked for a role, that role has it", RA.allowed("Production", "training") and RA.roles_for("training") == ["Production"])
w.close()
n = sum(checks)
print(f"CHECK A DRAFT QT 4.363.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
