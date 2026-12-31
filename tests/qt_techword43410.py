"""4.341.0 (TW-3, open item 263), offscreen: Review sends the open findings no macro fixes to Word, an answer takes its line away;
what Word's Technical Edit window reports shows under its line in "Complete means" and on the Overview's board, and no state or
count moves; Review again and it goes. With no effort's list nothing is written. Fictional content."""
import datetime, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
import docxw, effort as E, standboard as SB, techword as TW
from skqt import design as theme
from skqt import mainwin as MW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
home = os.path.join(tmp, "Kestrel"); os.makedirs(os.path.join(home, "Volumes"))
LIST = os.path.join(home, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
d = docxw.Doc(); d.heading("2.1 Kestrel Operations", 2)
for p in ("The the operations team staffs the ground station around the clock.", "The process was reviewed by the board, and the tool logs each fault.",
          'The crew said "ready" at the gate.'):
    d.para(p)
draft = os.path.join(home, "Volumes", "Kestrel Volume II draft 2.docx"); d.save(draft)
folder = os.path.join(home, "Stationkeeper Data")

app = QApplication([]); theme.apply(app)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.open_effort("Kestrel")
import docversions as DV
lib = DV.Library(w.ws.p("documents"))
filed, _ = lib.add(draft, [{"x": "The process was reviewed by the board."}], role="reference", category="ours", draft=True)
filed["draft"], filed["volume"] = True, "Volume II Management"; lib.save()
w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
pg.add_files([draft]); app.processEvents()
check("nothing is sent before Review", not os.path.exists(os.path.join(folder, TW.OPEN)))
pg.run(draft, "full")


def sent():
    return next(iter(json.load(open(os.path.join(folder, TW.OPEN), encoding="utf-8"))["drafts"].values()))


rules = [x["rule"] for x in sent()["open"]]
check("Review sends what no macro fixes", "passive" in rules and not {"doubled", "quotes"} & set(rules), rules)
pg.mark("Skipped", [next(f for f in pg.found if f["rule"] == "passive")])
check("an answer takes its line away", "passive" not in [x["rule"] for x in sent()["open"]], sent())
read = sent()["reviewed"]


def report(at):
    with open(os.path.join(folder, TW.WORD), "w", encoding="utf-8-sig") as fh:
        json.dump({"format": 1, "drafts": {os.path.basename(pg.cur): {"draft": sent()["draft"], "at": at.isoformat(timespec="seconds"), "by": "Avery Finch", "kinds": [
            {"rule": "quotes", "found": 2, "fixed": 2, "left": 0, "hand": False}, {"rule": "doubled", "found": 1, "fixed": 0, "left": 1, "hand": False}]}}}, fh)


line = w.finish_line
before = dict(line.refresh())
report(datetime.datetime.now() + datetime.timedelta(minutes=5))
s = line.refresh()
check("Word's report changes no count and no state", all(s[k] == before[k] for k in ("done", "of", "part", "state", "says")) and s["word"], (before["says"], s["says"]))
panel = line.open(); app.processEvents()
texts = [x.text() for x in panel.findChildren(QLabel)]
check("it shows under its lines in Complete means", sum(t.startswith("Done in Word, ") for t in texts) == 1 and any(t.startswith("1 left in Word, ") for t in texts) and any("2 fixed, 0 left. Copy Review checks it on the next draft." in t for t in texts), texts)
panel.close()
row = next(r for r in SB.board(w.ws, w.effort_path)["jobs"] if r["key"] == "techedit")
check("the board says it on the draft", len(row["kids"]) == 1 and "2 fixed, 1 left." in row["kids"][0]["says"], [k["says"] for k in row["kids"]])
report(datetime.datetime.now() - datetime.timedelta(days=1))
check("a report from before the review is not shown", not line.refresh()["word"])
report(datetime.datetime.now() - datetime.timedelta(seconds=1))
import time; time.sleep(1.1)
pg.run(draft, "full")
check("Review again: Word's report goes, Copy Review has read the draft", sent()["reviewed"] > read and not line.refresh()["word"], (read, sent()["reviewed"]))
out = pg.make_copy() if pg.mark("Accepted", [next(f for f in pg.found if f["rule"] == "doubled")]) or True else None
check("the edited copy is named for Word", out and sent()["copy"] == os.path.basename(out), sent()["copy"])
import unfiled as UF
w.work_on(UF.NAME); w.rail_go("techedit"); app.processEvents()
loose = os.path.join(tmp, "Kestrel loose.docx"); d.save(loose)
pg.add_files([loose]); pg.run(loose, "full")
check("no effort: nothing is written beside the draft", not os.path.exists(os.path.join(tmp, "Stationkeeper Data", TW.OPEN)) or getattr(w, "effort_path", None), getattr(w, "effort_path", None))
w.close()
print(f"QT TECH WORD {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
import hangguard; hangguard.end(0 if all(checks) else 1)
