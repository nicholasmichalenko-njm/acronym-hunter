"""4.267.0 (V1, "Voice" on claude/stationkeeper-technical-editing-direction.md): the voice checks offscreen. Rules shows
the three voice rows as Ours (no Chicago paragraph) with what each belongs to, and the We or the company name choice;
the Style Sheet keeps the effort's weak promise words; Copy Review filters by Voice and reads the company's short name
from the Folder plan. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, folderplan as FPL, ruleset as RS, techsheet as TS, techvoice as TV
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)   # 4.268.0: an effort's own value is asked first
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt.rulecells import COL_FROM

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()

w.go("rules"); app.processEvents()
v = w.rules_page.view
v.show_tab("Writing"); app.processEvents()
for rid in ("voice_person", "voice_tense", "voice_weak"):
    r = v.select(rid); app.processEvents()
    check(f"Rules: {rid} reads Ours in the Source column, never Chicago", r is not None
          and v.t.item(v.row_of(rid), COL_FROM).text() == "Ours" and "CMOS" not in v.p_info.text())
    check(f"... the panel says what {rid} belongs to", "What it belongs to" in v.p_info.text() and "Ours" in v.p_info.text())
v.select("voice_tense")
check("Rules: the tense row says it rests on plain language", "plain language" in v.p_info.text().lower())
v.select("voice_person")
check("Rules: We or the company name offers its three choices",           # 4.270.0: choices are a row of buttons
      [b.text() for b in v.opt_buttons] == ["Not set", "We", "The company name"], [b.text() for b in v.opt_buttons])
v.use_value("We"); app.processEvents()
check("... picked for every effort, Copy Review reads it", RS.writing_values(cfg, w.ws)["voice_person"] == "We"
      and TS.for_review(cfg, w.ws)["values"]["voice_person"] == "We")
v.select("serial_comma")
check("a Chicago rule still names its paragraph", "CMOS 6.19" in v.p_info.text() and v.t.item(v.row_of("serial_comma"), COL_FROM).text() != "Ours")

w.go("stylesheet"); app.processEvents()
sp = w.stylesheet_page if hasattr(w, "stylesheet_page") else None
check("Style Sheet: the starter weak words are listed", sp is not None and sp.weak.count() == len(TV.WEAK))
sp.add_weak(["vow to"]); sp.remove_weak(["might"]); app.processEvents()
check("... added and removed for this effort", "vow to" in TS.sheet(w.ws)["weak"] and "might" not in TS.sheet(w.ws)["weak"]
      and sp.weak.count() == len(TV.WEAK))

plan = FPL.load(cfg); plan["company"] = "Kestrel"; FPL.save(cfg, plan)
w.go("techedit"); app.processEvents()
tp = w.techedit_page
check("Copy Review: Voice is a kind to filter by", tp.f_group.findText("Voice") >= 0)
check("Copy Review: the company's short name comes from the Folder plan", tp.refs().get("company") == "Kestrel")

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
