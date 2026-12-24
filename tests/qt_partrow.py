"""QP-3 offscreen (open item 269): Quick Parts, the row. A picture of the part itself, the styles it uses, its place in
Word; Rename (a name another part has is refused, in words); Word menu; Edit in Word, then Save Back: one new version,
in every set that used the part, a typing slip fixed without rebuilding it; Save Back with nothing saved, or while Word
has it open, says so and changes nothing; the copy waits when the page is opened again. Fictional files."""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import partpicture as PPX, partvariant as PV, stylelib as SL
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D, partpaint, partrow as PR
from skqt.mainwin import MainWindow
from _partsfixture import put, st, t, table_part

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
src = os.path.join(tmp, "Kestrel tables.docx")
put(src, [table_part("Labor table", "Tables", "tbls", "A1111111-1111-1111-1111-111111111111", t("Table 1. Labor by siet")),
          table_part("Risk table", "Tables", "tbls", "A3333333-3333-3333-3333-333333333333", t("Table 2. Risks"))],
    [st("Cap7", "caption"), st("TT9", "Table Text", '<w:rPr><w:sz w:val="16"/></w:rPr>')])
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.go("designs"); app.processEvents()
pp = w.designs_page
said = []
_status, _toast = w.status, w.toast
w.status = lambda m, *a, **k: (said.append(m), _status(m, *a, **k))[1]
w.toast = lambda m, *a, **k: (said.append(m), _toast(m, *a, **k))[1]
dlg = pp.bring_in(src, run=False)
for x in dlg.plan["pages"]:
    x["keep"] = False
dlg.fill(); dlg.count(); _d, items = dlg.go(); app.processEvents()
lab = "q:" + next(i for i in items if pp.lib.base_of(i) == "Labor table")["id"]
tab = next(i for i in range(pp.tabs.count()) if pp.tabs.tabData(i) == "tables"); pp.tabs.setCurrentIndex(tab); app.processEvents()
pp.select(lab); app.processEvents()


def row(pid=None):
    return pp.rows.itemWidget(pp.rows.item(pp.row_ids.index(pid or pp.cur)))


def buttons(pid=None):
    return [b.text() for b in row(pid).findChildren(QPushButton)]


check("the row holds Rename, Edit in Word, and its place in Word", [x.lower() for x in buttons()] == ["rename", "edit in word", "word menu: tables, tables"], buttons())
check("every button of the row is inside it", all(row().rect().contains(b.mapTo(row(), b.rect().bottomRight())) for b in row().findChildren(QPushButton)))
check("and the styles it uses", any("Table Text" in x.text() for x in row().findChildren(QLabel, "partUses")))
pics = [x for x in row().findChildren(QLabel) if x.pixmap() and not x.pixmap().isNull()]
check("and a picture of the part itself", len(pics) == 1)
img = pp.thumb.pixmap().toImage()
found = {img.pixelColor(x, y).name() for x in range(0, img.width(), 7) for y in range(0, img.height(), 7)}
check("with the caption row's own fill", "#1f3864" in found, sorted(found)[:8])
b = PPX.of_item(pp.lib, pp.lib.get(lab[2:]))
check("its merged row, widths and sizes are read from the file", b[0]["cols"] == [6000, 3000] and b[0]["rows"][0][0]["span"] == 2
      and b[0]["rows"][1][0]["blocks"][0]["size"] == 8.0, b)

check("Rename: a name another Quick Part has is refused, and says so", PR.rename(pp, lab, "risk table") is False and "Another Quick Part" in said[-1], said[-1:])
check("Rename", PR.rename(pp, lab, "Kestrel Labor Table") and any("Kestrel Labor Table" in x.text() for x in row().findChildren(QLabel)), said[-1:])
check("still the row picked", pp.cur == lab and "is now Kestrel Labor Table" in said[-1])
PR.word_menu(pp, lab, run=False)
check("Word menu...: one form with the menu and the category", pp.menu_dialog.windowTitle() == "Where Kestrel Labor Table is in Word", pp.menu_dialog.windowTitle())
check("moved in Word", PR.word_menu(pp, lab, category="03 Tables", gallery="docParts") and any("Quick Parts, 03 Tables" in x for x in buttons()), buttons())

ks = [pp.new_set(name=n) for n in ("RFP parts", "Program parts")]
for k in ks:
    pp.add_to_set(k["id"], [lab])
opened = []
path = PR.edit(pp, lab, opener=opened.append); app.processEvents()
check("Edit in Word opens the part on its own, by its name", opened == [path] and os.path.basename(path) == "Kestrel Labor Table.docx", path)
check("Save Back is on the row now", "Save Back" in buttons(), buttons())
check("and inside the row", all(row().rect().contains(b.mapTo(row(), b.rect().bottomRight())) for b in row().findChildren(QPushButton)))
check("nothing saved in Word yet: said, nothing changed", PR.save_back(pp, lab) is None and "Nothing has been saved" in said[-1] and pp.lib.get(lab[2:]) is not None, said[-1:])
lock = os.path.join(os.path.dirname(path), "~$" + os.path.basename(path)[2:]); open(lock, "w").close()
check("still open in Word: said, nothing changed", PR.save_back(pp, lab) is None and "still open in Word" in said[-1], said[-1:])
os.remove(lock)
pp.refresh(); app.processEvents()
check("the copy waits: opened again, it is the same file", PR.edit(pp, lab, opener=opened.append) == path and "Save Back" in buttons(lab))
files = {n: zipfile.ZipFile(path).read(n) for n in zipfile.ZipFile(path).namelist()}
with zipfile.ZipFile(path, "w") as z:
    for n, x in files.items():
        z.writestr(n, x.replace(b"siet", b"site"))
new = PR.save_back(pp, lab); app.processEvents()
words = "".join(e.text or "" for e in PV.body(PV.load(*PV.source_of(pp.lib, new))[4]).iter(PV.q("t"))) if new else ""
check("Save Back: the slip is fixed", "Labor by site" in words, words)
check("in every set that used it", all(SL.get_set(pp.lib, k["id"])["items"] == ["q:" + new["id"]] for k in ks))
check("the same name and place, one row, no copy left behind", pp.lib.base_of(new) == "Kestrel Labor Table" and pp.cur == "q:" + new["id"]
      and "Save Back" not in buttons() and any("Quick Parts, 03 Tables" in x for x in buttons()) and not PR.editing(pp, lab[2:]) and len(pp.row_ids) == 2, buttons())
p2 = PR.edit(pp, pp.cur, opener=opened.append)
check("a copy can be let go", os.path.isfile(p2) and "Let go of the copy in Word" in [a.text() for a in pp.row_menu(run=False).actions()])
PR.drop(pp, pp.cur); app.processEvents()
check("... and the part is as it was", not os.path.exists(p2) and "Save Back" not in buttons())
if os.environ.get("SK_SHOT"):
    PR.edit(pp, pp.cur, opener=opened.append); app.processEvents(); w.grab().save(os.environ["SK_SHOT"])
w.close()
print(f"{sum(checks)}/{len(checks)} passed")
import hangguard
sys.stdout.flush(); hangguard.end(0 if all(checks) else 1)
