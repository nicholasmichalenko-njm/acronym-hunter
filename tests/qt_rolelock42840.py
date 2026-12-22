"""4.284.0 (PR-B, claude/stationkeeper-roles-direction.md; his card "Admin password, shared"): the admin's lock on
the roles. Unlocked by default; a password set on Settings > Roles greys each role's tools, the admin names and the
lock itself on every PC that reads the Global Standards folder until an admin unlocks with their name and the password
(until the app closes); the password is never saved, only a salted hash; a team pack's Undo does not lift it; removing
the lock file clears a forgotten password."""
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
import effort as E, roleaccess as RA, rolelock as RL, teamlib, teampack as TP, workspace as W, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, modes as MO
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
check("no lock to begin with: nothing is held", not RL.locked(cfg) and not RL.held(cfg))

for bad in (("abc", "R. Diaz"), ("long enough", "")):
    try:
        RL.set_lock(cfg, *bad); check("... refused " + repr(bad), False)
    except ValueError:
        pass
d = RL.set_lock(cfg, "kestrel-pass", "R. Diaz, M. Chen; r. diaz", by="Admin")
raw = open(RL.path(cfg), encoding="utf-8").read()
check("set: kept beside Global Standards.xlsx, the admins named once each, the password never written",
      os.path.dirname(RL.path(cfg)) == teamlib.folder(cfg) and d["admins"] == ["R. Diaz", "M. Chen"]
      and "kestrel-pass" not in raw and len(d["salt"]) == 32 and d["rounds"] >= 100000)
check("... the one who set it stays unlocked in this run", RL.locked(cfg) and not RL.held(cfg))
RL.lock_again(cfg)
check("Lock again greys it here", RL.held(cfg))
check("a wrong password, or a name that is not an admin, does not unlock", not RL.unlock(cfg, "R. Diaz", "wrong-pass")
      and not RL.unlock(cfg, "J. Smith", "kestrel-pass") and RL.held(cfg))
check("an admin's name (any capitals) and the password unlock", RL.unlock(cfg, "  m. chen ", "kestrel-pass") and not RL.held(cfg))
RL._open.clear()
check("the unlock lasts until the app closes (a new run is held)", RL.held(cfg))
try:
    RL.take_off(cfg); check("taking it off while held is refused", False)
except PermissionError:
    check("taking it off while held is refused", True)
pack = os.path.join(tmp, f"Team{TP.EXT}")
TP.make(cfg, pack, ["access"], lock=("access",), name="Team")
info, data = TP.read(pack); TP.install(cfg, info, data)
try:
    TP.undo(cfg)
except Exception:
    pass
check("a team pack and its Undo do not lift it", RL.held(cfg))

# ---------------------------------------------------------------- in the window
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel")
MO.save(my_name="", home_layout={}, hide_other_roles=False, rail_collapsed=[], stage_tools=True)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); w.go("settings"); app.processEvents()
sp = w.settings_page; sp.section("Roles"); app.processEvents()
rt, lk = sp.role_tools_card, sp.role_lock_card
rt.role.setCurrentText(RA.DESIGNER); app.processEvents()
check("held: every tick and Add role are greyed, the note says the admin keeps it", not any(c.isEnabled() for c in rt.ticks.values())
      and not rt.add_btn.isEnabled() and "Kept in place by the admin" in rt.note.text())
check("... the lock card says who the admins are and offers only Admin unlock...", "R. Diaz, M. Chen" in lk.state.text()
      and lk.unlock_btn.isVisibleTo(w) and not lk.set_btn.isVisibleTo(w) and not lk.off_btn.isVisibleTo(w)
      and "not security" in lk.why.text())
before = RA.tools_of(RA.DESIGNER)
rt.tick("acronyms", True)
check("... a tick sent anyway changes nothing", RA.tools_of(RA.DESIGNER) == before and rt.add_role("Proofreader") is None)
check("a wrong unlock says so and stays held", lk.unlock("R. Diaz", "nope") is False and RL.held(cfg))
check("Admin unlock... with the right name and password opens the lists", lk.unlock("R. Diaz", "kestrel-pass") is True
      and all(c.isEnabled() for k, c in rt.ticks.items() if __import__("skqt.roletoolsview", fromlist=["x"]).pages_of(k))
      and lk.set_btn.text() == "Change the password..." and lk.off_btn.isVisibleTo(w) and "Unlocked here" in lk.state.text())
rt.tick("acronyms", True)
check("... and a change saves", RA.allowed(RA.DESIGNER, "acronyms"))
rt.reset()
check("Change the password... needs both passwords the same", lk.set_lock("R. Diaz", "new-pass-1", "new-pass-2") is None
      and RL.unlock(cfg, "R. Diaz", "kestrel-pass"))
check("... and changes it (the admins too)", lk.set_lock("R. Diaz", "new-pass-1", "new-pass-1") == ["R. Diaz"] and RL.admins(cfg) == ["R. Diaz"])
RL._open.clear()
check("... the old password no longer opens it", not RL.unlock(cfg, "R. Diaz", "kestrel-pass") and RL.unlock(cfg, "R. Diaz", "new-pass-1"))
lk.fill()
check("Take the lock off removes it for every PC", lk.take_off(answer=True) and not RL.locked(cfg)
      and not os.path.exists(RL.path(cfg)) and lk.set_btn.text() == "Lock with a password..." and "No lock" in lk.state.text())
RL.set_lock(cfg, "kestrel-pass", "R. Diaz"); RL._open.clear()
os.remove(RL.path(cfg)); lk.fill(); rt.fill_ticks()
check("a forgotten password: removing the lock file from the folder clears it", not RL.held(cfg) and rt.add_btn.isEnabled())

MO.save(my_name="", home_layout={}, hide_other_roles=False, rail_collapsed=[])
n = sum(checks)
print(f"QT ROLE LOCK 4.284.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
