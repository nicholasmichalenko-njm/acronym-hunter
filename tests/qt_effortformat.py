"""3.36.0 Effort Formatting, offscreen: a page under Effort with this effort's formatting on top of the team's
standards. A value set here is the effort's only (the team standard is untouched) and Fix a Copy and templates use it;
Reset takes it back; a change for one volume holds for that volume only; the RFP's rules show beside each value, in red
when the value breaks them; from 4.334.0 each value is a dropdown (qt_setvalues43340) and a value goes into a Global set
from its right-click menu, with Undo;
Every setting opens Production Standards on this effort (amber band), and the menu opens the team's standards (blue)."""
from PySide6.QtCore import Qt
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, prodrules as PRL, effortformat as EFM, roleaccess as RA
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
import skqt.mainwin as MW
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel"); app.processEvents()
check("the effort's page is Formatting's in the menu (4.305.0), for the Production role too", MW.RAIL_OF["effortfmt"] == "prodstd" and "effortfmt" not in MW.SHOWN_AS
      and RA.allowed("Production", "effortfmt") and not RA.allowed("Author", "effortfmt"))
w.go("effortfmt"); app.processEvents()
pg = w.effortfmt_page
check("the page opens on the effort, amber band, every value the team's", pg.body.isVisible() and "Kestrel only" in pg.band.text()
      and "Nothing yet" in pg.changes.text())
team_font = PRL.load(cfg)["company"]["variables"]["body_font"]
check("each value shows what is in use, and the set it comes from", pg.rows["body_font"].pick.currentText() == f"{team_font} (Efforts)" and pg.rows["body_font"].came.text() == "Efforts")
pg.edited("body_font", "Arial"); pg.edited("body_size", 12.0); pg.edited("caption_table", "below"); pg.edited("heading_font", "Calibri")
std = PRL.for_effort(cfg, w.ws)
check("this effort's values are in force", std["variables"]["body_font"] == "Arial" and std["variables"]["body_size"] == 12.0
      and std["style_defs"]["Heading 2"]["font"] == "Calibri"
      and next(c for c in std["captions"] if c["label"] == "Table" and c["part"] == "body")["position"] == "below")
check("the team's standards are untouched", PRL.load(cfg)["company"]["variables"]["body_font"] == team_font)
check("Changed for this effort lists them", "Body text: Font" in pg.changes.text() and "Captions: Table captions" in pg.changes.text()
      and pg.rows["body_font"].came.text() == "Set for Kestrel")
pg.reset("caption_table")
check("Reset takes one back to the team's", EFM.get(cfg, w.ws, "caption_table")["effort"] is None
      and next(c for c in PRL.for_effort(cfg, w.ws)["captions"] if c["label"] == "Table" and c["part"] == "body")["position"] == "above")
data, eid, default, vols = EFM.ids(cfg, w.ws)
pg.set_etype("rfp_limited"); app.processEvents()
data, eid, default, vols = EFM.ids(cfg, w.ws)
check("the effort takes an effort type here", eid == "rfp_limited" and pg.etype.currentData() == "rfp_limited")
cost = vols[-1]
pg.scope.setCurrentIndex(pg.scope.findData(cost)); pg.fill()
pg.edited("table_size", 8.0)
check("a change for one volume holds for that volume only", PRL.for_effort(cfg, w.ws, type_id=cost)["variables"]["table_size"] == 8.0
      and PRL.for_effort(cfg, w.ws, type_id=vols[0])["variables"]["table_size"] != 8.0 if len(vols) > 1 else
      PRL.for_effort(cfg, w.ws, type_id=cost)["variables"]["table_size"] == 8.0)
check("a volume inherits the effort's every-volume values", pg.rows["body_font"].pick.currentText().startswith("Arial"))
pg.scope.setCurrentIndex(0); pg.fill()
from skqt.custdocs import Ctx
reg = Ctx(w).reg
reg.add("Format", "Font", "12-point Times New Roman"); reg.add("Format", "Margins", "1-inch margins")
pg.refresh()
check("the RFP's rule shows beside the value, in red where it breaks it", "The customer requires Times New Roman" in pg.rows["body_font"].came.text()
      and pg.rows["body_font"].bad)
pg.edited("body_font", pg.rfp_map["body_font"][0])
check("Use it takes the RFP's value", EFM.get(cfg, w.ws, "body_font")["shown"] == "Times New Roman" and not pg.rows["body_font"].bad)
import setvalues as SV
held = lambda: SV.held(cfg, "", SV.FMT)["fmt:body_size"]["at"]
pg.edited("body_size", 13.0)
e = pg.table.give("body_size", "")
check("Put This Value in a Global Set writes it into that set, and the effort has it from there",
      e and held() == 13.0 and pg.rows["body_size"].came.text() == "Efforts"
      and EFM.history(cfg)[-1]["field"] == "body_size")
pg.undo_keep()
check("Undo puts the set back", held() != 13.0 and pg.rows["body_size"].came.text() == "Set for Kestrel" and EFM.history(cfg)[-1].get("undone"))
check("library parts list where each comes from", pg.parts.rowCount() >= 10 and pg.parts.item(0, 1).text())
pg.every_setting(); app.processEvents()
sp = w.prodstd_page
check("Every setting opens Production Standards on this effort, amber band", w.stack.currentWidget() is sp and sp.mode == "effort"
      and sp.scope == "effort" and "Kestrel only" in sp.band.text() and sp.band_back.isVisible()
      and sp.work["variables"]["body_font"] == "Times New Roman")
sp.vol_pick.setCurrentIndex(sp.vol_pick.findData("effortvol:" + cost)); sp.picked(); app.processEvents()
check("there, one volume of the effort", sp.scope == "effortvol" and sp.work["variables"]["table_size"] == 8.0)
it = next(i for i in sp.binder.items if i["path"] == ("variables", "caption_size"))
it["w"].setValue(7.0); sp.save()
check("a change there is the volume's, in the effort", EFM.layer(w.ws, cost)["variables"].get("caption_size") == 7.0
      and PRL.load(cfg)["company"]["variables"]["caption_size"] != 7.0)
w.go("prodstd"); app.processEvents()
check("the menu opens the team's standards, blue band, no effort scope", sp.mode == "team" and sp.scope == "team"
      and "every effort" in sp.band.text() and not sp.band_back.isVisible() and sp.scope_box.findData("effort:") < 0
      and not sp.this_effort.isVisible())
# 3.38.0: the effort's response type (Rule 4) and the rules it departs from
w.go("effortfmt"); app.processEvents(); pg.refresh(); app.processEvents()
pg.resp.setCurrentIndex(pg.resp.findData("RFI")); pg.set_resp(); app.processEvents()
check("3.38.0: the effort's response type is kept and reaches its standard (Rule 4)", PRL.for_effort(cfg, w.ws)["response_type"] == "RFI")
pg.resp.setCurrentIndex(0); pg.set_resp(); app.processEvents()
check("3.38.0: From the effort type takes the effort's own response type away", "response_type" not in (w.ws.get("prod_std") or {}))
items = [pg.rules_list.item(i) for i in range(pg.rules_list.count())]
check("3.38.0: every rule is listed, ticked (followed)", len(items) >= 13 and all(it.checkState() == Qt.Checked for it in items))
r2 = next(it for it in items if it.data(Qt.UserRole) == "2")
r2.setCheckState(Qt.Unchecked); app.processEvents()
check("3.38.0: unticking a rule takes it out of force for this effort only", "2" in PRL.for_effort(cfg, w.ws)["_rules_off"]
      and "2" not in PRL.for_effort(cfg)["_rules_off"])
import rulebook as RB
RB.set_on(cfg, 9, False); pg.refresh(); app.processEvents()
r9 = next(pg.rules_list.item(i) for i in range(pg.rules_list.count()) if pg.rules_list.item(i).data(Qt.UserRole) == "9")
check("3.38.0: a rule off for every effort shows greyed, and says so", not (r9.flags() & Qt.ItemIsEnabled) and "Off for every effort" in r9.text())
RB.set_on(cfg, 9, True); RB.set_effort_on(w.ws, 2, True)
# 3.48.0: the footer box is Rule 7's team line, with the field menu
pg.scope.setCurrentIndex(0); app.processEvents()
pg.edited("team_line", "Kestrel Systems proprietary")
std = EFM.effort_std(cfg, w.ws)
check("Effort Formatting's footer box sets Rule 7's team line for this effort", std["variables"].get("team_line") == "Kestrel Systems proprietary"
      and "team_line" in pg.rows and "team's line" in EFM.FIELD["team_line"][2])
import hfbuild as HB
check("... which every Rule 7 footer of the effort then reads", HB.team_line(std) == "Kestrel Systems proprietary")
from skqt.fieldpicker import FieldButton
for k in ("hf_left", "hf_center", "hf_right", "team_line", "marking"):
    if k in pg.rows:
        pg.rows[k].open_new()
fbs = [b for b in pg.findChildren(FieldButton)]
check("the header and footer boxes each have a field menu (the marking aside)", len(fbs) == 4, len(fbs))
w.close()
n = sum(checks)
print(f"QT EFFORT FORMAT PASS ({n}/{len(checks)})" if n == len(checks) else f"QT EFFORT FORMAT FAIL ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
