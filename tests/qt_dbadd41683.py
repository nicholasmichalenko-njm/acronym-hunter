"""4.168.3 offscreen: Add to the Acronym Database, end to end (Nicholas 2026-12-09 11:49 MT: "does adding them to the database, add
them to the database file uploaded in team references?.if so, when and how is it pushed? Confirm adding to the database
works"). The answer the app gives, held here: the term and its meaning are written at once into the Acronym Database
(acronym_database.csv in the Stationkeeper Data folder), the file Words and Terms > Load a database... fills. The file
he loaded is never changed. Loading his file again keeps what he added by hand. Fictional content (Kestrel)."""
import csv, hashlib, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_THEME"] = "light"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import effort as E, office_pdf as OP
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as D
from skqt.mainwin import MainWindow
from skqt import effortlistextras as LX
import acrmeanings as MN
import hangguard

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def db():
    return {(r["Term"], r["Definition"]) for r in csv.DictReader(open(A.DB_FILE, encoding="utf-8-sig"))}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


mine = os.path.join(tmp, "My acronym database.csv")              # the file he keeps and loads
with open(mine, "w", encoding="utf-8-sig", newline="") as f:
    w_ = csv.writer(f); w_.writerow(["Term", "Definition"]); w_.writerow(["KGS", "Kestrel Ground Station"]); w_.writerow(["µV", "microvolt"])
before = sha(mine)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
A.CHOICES_FILE = os.path.join(tmp, "choices.json")
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L0 = E.EffortList(LIST, "Kestrel"); L0.pending = True; L0.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); D.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show()
w.open_effort("Kestrel")
info = w.settings_page.load_master(mine)
check("Words and Terms > Load a database... fills the Acronym Database", info and ("KGS", "Kestrel Ground Station") in db() and ("µV", "microvolt") in db(), db())
check("... which is acronym_database.csv in the Stationkeeper Data folder, not his file", os.path.dirname(A.DB_FILE) == os.environ["SK_DATA_DIR"]
      and os.path.basename(A.DB_FILE) == "acronym_database.csv" and os.path.abspath(A.DB_FILE) != os.path.abspath(mine))
w.go("acronyms"); app.processEvents()
s = w.acronym_page.session
s.effort.add_or_update("KQZ", change_note="test", Definition="Kestrel Quartz Zone °C", Type="Acronym", Status=E.IN)
s._save_effort_list()
lp = w.acrlist_page
w.go("acrlist"); app.processEvents()
check("before: the database does not hold KQZ", "KQZ" not in {t for t, _d in db()} and MN.not_in_database(s, ["KQZ"]) == ["KQZ"])
got = LX.to_database(lp, terms=["KQZ"])
check("Add to the Acronym Database says one was added", got == {"added": 1, "updated": 0, "same": 0}, got)
check("... and it is in the database file at once, symbols kept", ("KQZ", "Kestrel Quartz Zone °C") in db(), [r for r in db() if r[0] == "KQZ"])
check("... the app knows it straight away, with no restart", MN.not_in_database(s, ["KQZ"]) == [])
check("... adding it again changes nothing", LX.to_database(lp, terms=["KQZ"]) == {"added": 0, "updated": 0, "same": 1})
check("the file he loaded is not changed", sha(mine) == before)
with open(mine, "a", encoding="utf-8-sig", newline="") as f:
    csv.writer(f).writerow(["KTV", "Kestrel Test Vehicle"])
info2 = w.settings_page.load_master(mine)
check("loading his file again adds its new row", info2 and info2["added"] == 1 and ("KTV", "Kestrel Test Vehicle") in db(), info2)
check("... and keeps the term he added by hand", ("KQZ", "Kestrel Quartz Zone °C") in db())
# ---- 4.168.3: Save a copy as... (his word 2026-12-09 14:09 MT: "I will take those two optional extras")
import acrdb
rp = w.refs_page
rp.open_list("database")
acts = [a.text() for a in rp.bar.more_menu.actions()]
check("Words and Terms: the database's More has Save a Copy As...", "Save a Copy As..." in acts, acts)
out = os.path.join(tmp, "out", "Acronym Database copy")
os.makedirs(os.path.dirname(out))
said = []
w.status = lambda m, *a, **k: said.append(m)
got = rp.save_db_as(out)
copy = out + ".csv"
check("it writes a CSV where he says, named .csv", got == copy and os.path.isfile(copy), got)
rows = {(r["Term"], r["Definition"]) for r in csv.DictReader(open(copy, encoding="utf-8-sig"))}
check("... holding every term of the Acronym Database, the ones added by hand too, symbols kept", rows == db()
      and ("KQZ", "Kestrel Quartz Zone °C") in rows and ("µV", "microvolt") in rows, rows ^ db())
check("... starting with the mark Excel reads Unicode by", open(copy, "rb").read(3) == b"\xef\xbb\xbf")
check("... and the line says how many terms and where", said and f"{len(A.read_db_rows())} terms" in said[-1] and "Acronym Database copy.csv" in said[-1], said[-1:])
check("the Acronym Database and his loaded file are as they were", ("KQZ", "Kestrel Quartz Zone °C") in db() and os.path.isfile(A.DB_FILE))
check("the copy loads back as a database", acrdb.save_as(os.path.join(tmp, "out", "again.csv"))["rows"] == len(A.read_db_rows()))
check("saving over the Acronym Database is refused", rp.save_db_as(A.DB_FILE) is None and "Acronym Database itself" in rp.said.text(), rp.said.text())
n = sum(checks)
print(f"QT DBADD 41683 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
hangguard.end(0 if n == len(checks) else 1)
