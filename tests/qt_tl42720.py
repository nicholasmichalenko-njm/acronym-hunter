"""TL1-TL3 (4.272.0 to 4.274.0, open item 217) offscreen: Tools > Training library opens with no effort, lists the
Kestrel effort's picture lines with where they came from, Fix the text and Remove act on the row, a session reads a
dropped picture (readers given), shows the least sure line first, Confirm / Fix the text / Skip / Stop for now / Pick up
the session, and the answers land in the list as Not in an effort. Send to the trainer is on the page's More and gone
from Settings; another role sees who the page is for. Fictional (Kestrel)."""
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
A.DATA_DIR = os.path.join(tmp, "data"); os.makedirs(A.DATA_DIR)
import effort as E, workspace as W, effortrec as R, branding as BR, efftrain as ET, secure, sensitivity as S
import trainlib as TL
from types import SimpleNamespace
from PIL import Image
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import loosetools as TM

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


secure.ACTIVE = False
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
root = W.data_dir_for(LIST); os.makedirs(root, exist_ok=True)
BR.set_identity(R.Record(root), sensitivity="CUI")
secure.EFFORT_LEVEL = S.CUI
img = Image.new("RGB", (80, 20), "white")
ses = SimpleNamespace(ws=SimpleNamespace(root=root), effort=object())
a = ET.add(ses, "misread", "KSTR", "KSTL", ["Kestrel_SOW.pdf (p.2)"], crop=img)
b = ET.add(ses, "confirmed", "TWTA", "TWTA", ["Kestrel_SOW.pdf (p.3)"], crop=img)

app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
import roleaccess as _RA
check("no role but Admin has it until it is ticked (4.363.0)", not TM.offered(w, "training"))
_RA.set_tools(cfg, _RA.PM, _RA.tools_of(_RA.PM) | {"training"}); w.refresh_access(); app.processEvents()
check("Settings opens the Training Library (4.330.0)", TM.offered(w, "training") and w.settings_page.train_btn.text() == "Training library...")
TM.run(w, "training"); app.processEvents()
pg = w.training_page
check("the page opens with no effort open", w.stack.currentWidget() is pg)
check("the Kestrel lines are listed", pg.table.rowCount() == 2 and {pg.table.item(k, 3).text() for k in range(2)} == {"Kestrel"})
check("the top line counts the lines and the waiting", "2 line" in pg.p_lines.text() and "2 waiting" in pg.p_wait.text(),
      (pg.p_lines.text(), pg.p_wait.text()))
check("one main button: Start a session", pg.bar.main.text() == "Start a session")
check("More has Add pictures and Send to the trainer",
      [x.text() for x in pg.bar.more_menu.actions()] == ["Add pictures...", "Send to the trainer..."])
check("Fix and Remove wait for a row", not pg.b_fix.isEnabled() and not pg.b_remove.isEnabled())
pg.select(b["id"]); app.processEvents()
check("a row picked: Fix and Remove act on it", pg.b_fix.isEnabled() and pg.b_remove.isEnabled())
got = pg.fix("TWTA2")
check("Fix the text changes the line where it is kept", got and any(x["right"] == "TWTA2" for x in ET.load(root)))
pg.select(a["id"])
check("Remove takes the line out", pg.remove(ask=False) and pg.table.rowCount() == 1)

# a session on a dropped picture
pic = Image.new("RGB", (400, 120), "white"); pfile = os.path.join(tmp, "drop.png"); pic.save(pfile)
pg.session.read_fn = lambda _im: [((10, 10, 200, 40), "KESTREL LINK", 0.9, "read"), ((10, 60, 200, 90), "SOW 3.1", 0.7, "read")]
pg.session.second_fn = lambda _im: [((10, 60, 200, 90), "S0W 3.1")]
n = pg.add_pictures([pfile], S.PROP); app.processEvents()
sv = pg.session
check("a session reads the dropped picture", n == 2 and pg.stack.currentWidget() is sv, n)
check("the least sure line first, with what the second reader said", sv.line["read"] == "SOW 3.1" and "S0W 3.1" in sv.said.text(),
      sv.said.text())
check("the picture shows", sv.pic.pixmap() is not None and not sv.pic.pixmap().isNull())
check("Confirm is the main button, Fix waits for a change", sv.b_ok.isEnabled() and not sv.b_fix.isEnabled())
sv.edit.setText("SOW 3.1a"); app.processEvents()
check("a changed text: Fix the text on, Confirm off", sv.b_fix.isEnabled() and not sv.b_ok.isEnabled())
sv.fix(); app.processEvents()
check("the next line comes", sv.line["read"] == "KESTREL LINK" and "1 line" in sv.p_left.text())
sv.stop(); app.processEvents()
check("Stop for now: back to the list, the session waits", pg.stack.currentWidget() is pg.list_view
      and pg.bar.main.text() == "Pick up the session")
check("the fixed line is in the list as Not in an effort",
      any(pg.table.item(k, 3).text() == TL.LOOSE and pg.table.item(k, 2).text() == "SOW 3.1a" for k in range(pg.table.rowCount())))
pg.start_session(); app.processEvents()
check("Pick up the session comes back to the next line", pg.stack.currentWidget() is sv and sv.line["read"] == "KESTREL LINK")
sv.confirm(); app.processEvents()
check("the last answer ends the session and shows the list", pg.stack.currentWidget() is pg.list_view
      and pg.bar.main.text() == "Start a session" and pg.table.rowCount() == 3)

# Settings no longer sends; another role sees who the page is for
check("Settings has no Send training data button",
      not any(b.text().startswith("Send training data") for b in w.settings_page.findChildren(QPushButton)))
import roleaccess as RA
check("for the role it was ticked for", RA.roles_for("training") == ["Proposal Manager"])
check("an author does not open it", not RA.allowed("Author", "training"))
print(f"{sum(checks)}/{len(checks)} passed")
w.close()
sys.exit(0 if all(checks) else 1)
