"""3.0.4 Custom dictionaries (4.336.0: on Words and Terms), offscreen: start a dictionary, add typed words, search, change a spelling, remove
words, import a Word .dic, add the open effort's acronyms (with a definition), export for Word (and the dated copy), rename and
remove."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import customdict as CD, effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info)


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("refs"); app.processEvents()
c = w.refs_page; c.open_list("dictionaries"); app.processEvents()


def words():
    return [c.model.row_at(n).vals[0] for n in range(c.model.rowCount())]


check("Words and Terms has Custom Dictionaries, empty to start", c.pick_box.count() == 0 and not c.b_add.isEnabled() and "no dictionary yet" in c.kept.text(), c.kept.text())
check("3.77.0: one home: Settings has no dictionaries card", not hasattr(w.settings_page, "dict_card"))
did = c.new_dict("Kestrel Aerospace Custom")
check("New Dictionary starts one", did and c.pick_box.currentText() == "Kestrel Aerospace Custom" and not words())
c.add(); c.close_editor(); c.model.setData(c.model.index(0, 0), "CDRL, Talon  Kestrel-Lander;HERON CDRL")
check("typed words are added (spaces or commas between them)", len(words()) == 4 and c.kept.text().startswith("4 words"), (words(), c.kept.text()))
c.find.setText("tal"); app.processEvents()
check("search shows only the matches", words() == ["Talon"] and "1 of 4" in c.kept.text(), c.kept.text())
c.find.setText("")
c.model.setData(c.model.index(words().index("HERON"), 0), "HERON-1")
check("change a spelling", "HERON-1" in CD.Store(cfg).get(did)["words"])
c.table.selectRow(words().index("Kestrel-Lander"))
check("remove selected words", c.remove() == 1 and len(words()) == 3)
dic = os.path.join(tmp, "word.dic")
with open(dic, "w", encoding="utf-16") as f:
    f.write("Zeta\r\nCDRL\r\nalpha\r\n")
check("import a Word .dic: only the new words", c.import_dic(dic) == 2 and len(words()) == 5)
LIST = os.path.join(tmp, "K", "K_Effort_List.xlsx"); os.makedirs(os.path.dirname(LIST))
L = E.EffortList(LIST, "K"); L.pending = True; L.save()
w.efforts.put("K", path=LIST)
w.open_effort("K"); app.processEvents()
lst = E.EffortList(LIST, "K").load()
lst.rows["IMS"] = {"Status": "In the list", "Definition": "Integrated Master Schedule"}   # 3.76.0: in the list with a definition
lst.rows["TBD"] = {"Status": "Not a term", "Definition": "To be determined"}
w.record_page.effort_list = lambda: lst
c.refresh(); app.processEvents()
check("Add the effort's acronyms: those in the list with a definition", c.add_effort() == 1 and "IMS" in CD.Store(cfg).get(did)["words"]
      and "TBD" not in CD.Store(cfg).get(did)["words"])
out = os.path.join(tmp, "out.dic")
check("Export for Word writes the .dic", c.export(out) == out and open(out, "rb").read()[:2] == b"\xff\xfe" and len(CD.read_dic(out)) == 6)
kept = os.listdir(os.path.join(A.DATA_DIR, CD.EXPORTS))
check("... keeps a dated copy in the data folder", len(kept) == 1, kept)
c.with_effort.setChecked(True)
check("the effort's name can go in the file name", "K" in CD.Store(cfg).export_name(did, w.effort_name))
check("rename", c.rename_dict("Global words") and c.pick_box.currentText() == "Global words")
check("remove the dictionary", c.remove_dict(sure=True) and c.pick_box.count() == 0)
w.close()
t = sum(checks)
print(f"QT DICT {'PASS' if t == len(checks) else 'FAIL'} ({t}/{len(checks)})")
sys.exit(0 if t == len(checks) else 1)
