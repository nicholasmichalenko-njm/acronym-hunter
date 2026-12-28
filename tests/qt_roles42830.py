"""4.283.0 (PR-A, claude/stationkeeper-roles-direction.md; his card "Keep five, add two"): seven roles with editable
tool lists. Admin opens every tool; Graphic designer is new; each role's tools are ticked on Settings > Roles by menu
entry; the team's changes are kept in the Global Standards folder as what differs from the version's defaults, so every
PC that reads it follows them; Add role... makes a role of the team's own; Back to this version's list undoes changes."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import branding as BR, effort as E, roleaccess as RA, teamlib, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, modes as MO
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


# ---------------------------------------------------------------- the rules, no window
check("seven roles ship, the five kept and two added", RA.PROFILES == ("Proposal Manager", "Production", "Author", "Reviewer",
      "Capture", "Graphic designer", "Admin"))
check("4.363.0: a page that folded into another opens for the same roles as that one", RA.FOLDED and all(RA.allowed(r, k) == RA.allowed(r, to) for k, to in RA.FOLDED.items() for r in RA.PROFILES)
      and not RA.allowed("Author", "qpstd"))
check("Admin opens every page, even ones no other role has", all(RA.allowed("Admin", k) for k in RA.MENU))
check("... and is named only for a tool no other role has (4.363.0)", "Admin" not in RA.roles_for("checks") and RA.roles_for("training") == ["Admin"])
check("a Graphic designer opens Documents, Drafts and Graphics Review, not Shred, Acronyms, Redlining or the standards",
      all(RA.allowed(RA.DESIGNER, k) for k in ("library", "drafts", "graphicsreview", "deliverables"))
      and not any(RA.allowed(RA.DESIGNER, k) for k in ("assign", "acronyms", "redline", "prodstd", "techedit")))
check("Redlining is in the other roles' lists now, not open to all", "redline" not in RA.ALWAYS
      and all(RA.allowed(r, "redline") for r in ("Production", "Author", "Reviewer", "Capture")))
check("role words: graphic and designer mean Graphic designer, only Admin or Administrator alone means Admin, a role's own name means it",
      RA.profile_of("Graphic artist") == RA.DESIGNER and RA.profile_of("Lead designer") == RA.DESIGNER
      and RA.profile_of("Administrator") == RA.ADMIN and RA.profile_of("Contracts Administrator") != RA.ADMIN
      and RA.profile_of("Program admin assistant") != RA.ADMIN and RA.profile_of("Desktop publisher") == "Production"
      and RA.profile_of("graphic designer") == RA.DESIGNER)
check("a Graphic designer has an Overview layout of its own; Admin has the proposal manager's",
      BR.preset(RA.DESIGNER)["role"] == RA.DESIGNER and BR.preset(RA.ADMIN)["role"] == RA.ADMIN
      and BR.preset(RA.DESIGNER)["order"][0] == "graphics")

cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel")
MO.save(my_name="", home_layout={}, hide_other_roles=False, rail_collapsed=[])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()


def be(role):
    w.home_page.customize({"role": role, "order": BR.preset(role)["order"], "hidden": BR.preset(role)["hidden"]})
    w.refresh_access(); app.processEvents()


be(RA.DESIGNER)
check("a Graphic designer's own choice: Shred and Acronyms greyed, Documents and Drafts not",
      w.profile() == (RA.DESIGNER, "own") and w.step_btns["assign"].property("offrole") and w.step_btns["acronyms"].property("offrole")
      and not w.step_btns["library"].property("offrole") and not w.step_btns["drafts"].property("offrole"))
w.go("acronyms"); app.processEvents()
check("... opening Acronyms says who it is for", w.stack.currentWidget() is w.notice_page
      and "Graphic designer" in w.notice_page.text.text())

# ---------------------------------------------------------------- Settings > Roles
w.go("settings"); app.processEvents()
sp = w.settings_page
check("Settings has Roles again, with each role's tools", sp.section("Roles") >= 0 and sp.role_tools_card.isVisibleTo(w)
      and sp.roles_card.isVisibleTo(w))
rt = sp.role_tools_card
check("... the roles to pick are the seven", [rt.role.itemText(i) for i in range(rt.role.count())] == list(RA.PROFILES))
rt.role.setCurrentText(RA.DESIGNER); app.processEvents()
check("... a Graphic designer's ticks: Documents on, Drafts part (not Check a Draft), Shred off", rt.ticks["library"].checkState() == Qt.Checked
      and rt.ticks["drafts"].checkState() == Qt.PartiallyChecked and rt.ticks["assign"].checkState() == Qt.Unchecked
      and "this version's list" in rt.note.text())
rt.tick("acronyms", True); app.processEvents()
path = RA.roles_path(cfg)
saved = json.load(open(path, encoding="utf-8"))
check("ticking Acronyms opens it for the role, saved beside Global Standards.xlsx", RA.allowed(RA.DESIGNER, "acronyms")
      and os.path.dirname(path) == teamlib.folder(cfg) and not w.step_btns["acronyms"].property("offrole"))
check("... as what differs from this version's list (so later defaults still arrive)", saved["format"] == 1
      and set(saved["roles"][RA.DESIGNER]["add"]) == set(rt_p for rt_p in __import__("skqt.roletoolsview", fromlist=["x"]).pages_of("acronyms"))
      and saved["roles"][RA.DESIGNER]["drop"] == [], saved)
check("... and the note says the team changed it", "changed" in rt.note.text() and rt.reset_btn.isEnabled())
RA._team.clear(); RA._team.update({"roles": {}, "added": []})
RA.apply(cfg)
check("another start (another PC reading the folder) follows it", RA.allowed(RA.DESIGNER, "acronyms"))
rt.tick("drafts", False); app.processEvents()
check("clearing Drafts closes Drafts' pages for the role", not RA.allowed(RA.DESIGNER, "drafts") and not RA.allowed(RA.DESIGNER, "markups")
      and RA.allowed(RA.DESIGNER, "truth")   # 4.355.0 (LU-1): Facts and Numbers is Technical Editing's
      and w.step_btns["drafts"].property("offrole"))
rt.reset(); app.processEvents()
check("Back to this version's list undoes both, and nothing is kept", RA.tools_of(RA.DESIGNER) == RA.default_tools(RA.DESIGNER)
      and RA.DESIGNER not in json.load(open(path))["roles"] and not rt.reset_btn.isEnabled())
rt.role.setCurrentText(RA.ADMIN); app.processEvents()
check("Admin has every row ticked and none can be changed", all(c.checkState() == Qt.Checked and not c.isEnabled() for c in rt.ticks.values())
      and "every tool" in rt.note.text())
rt.role.setCurrentText("Author"); app.processEvents()
check("a row with some of its pages shows part-ticked (an author opens some of Shred)", rt.ticks["assign"].checkState() == Qt.PartiallyChecked
      and rt.ticks["assign"].toolTip().startswith("Some of its pages"))
made = rt.add_role("Proofreader")
check("Add role... makes a role of the team's own, starting with the Author's tools", made == "Proofreader" and RA.is_added("Proofreader")
      and RA.tools_of("Proofreader") == RA.tools_of("Author") and rt.role.currentText() == "Proofreader"
      and "Proofreader" in json.load(open(path))["added"])
check("... a name already taken is refused", rt.add_role("author") is None)
be("Proofreader")
check("... it can be my own role, and the menu follows its list", w.profile() == ("Proofreader", "own")
      and not w.step_btns["acronyms"].property("offrole") and RA.profile_of("proofreader") == "Proofreader")
w.go("settings"); app.processEvents()
rt.role.setCurrentText("Proofreader"); app.processEvents()
check("... only an added role can be removed", rt.remove_btn.isEnabled())
rt.role.setCurrentText("Author"); app.processEvents()
check("... (not Author)", not rt.remove_btn.isEnabled() and rt.remove_role(answer=True) is False)
rt.role.setCurrentText("Proofreader"); app.processEvents()
check("Remove role takes it off", rt.remove_role(answer=True) and "Proofreader" not in RA.profiles()
      and "Proofreader" not in json.load(open(path))["added"])
check("... a person who had it is the proposal manager by their own choice", w.profile()[0] == RA.PM)

# review: another PC saved a role since this one read the file; a change here keeps it
d = json.load(open(path)); d["added"].append("Pricing"); json.dump(d, open(path, "w"))
RA.set_tools(cfg, "Author", RA.tools_of("Author") - {"compare"})
check("a change here keeps a role another PC added since this one read the list", "Pricing" in json.load(open(path))["added"]
      and "Pricing" in RA.profiles())
RA.remove_role(cfg, "Pricing"); RA.reset(cfg, "Author")

MO.save(my_name="", home_layout={}, hide_other_roles=False, rail_collapsed=[])
n = sum(checks)
print(f"QT ROLES 4.283.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
