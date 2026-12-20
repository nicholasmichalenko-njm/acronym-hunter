"""4.155.0 (FU1), offscreen: Our drafts' First use view (his words, 2026-12-07 10:44 MT: "cannot automatically edit a live
doc but give the user the option to do so ... the acronym is used from the point on after the first use is found"). The
findings in reading order; spelled out but never used again is shown and fixed only when he says; Fix and Leave as it is
are kept for the volume, so the next draft asks only what is new; the answers are written for the macros
(Stationkeeper Data\\first_use_fixes.json) with edits Word can find again; the draft is never changed. Fictional content."""
import json, os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, office_pdf as OP, acrmore as AM, docxw, firstusefix as FX, effortdata as ED
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt.acrdrafts import open_drafts

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show()
w.open_effort("Kestrel")
__import__("firstusestart").put_need(w.ws, 2)   # FT-A (4.232.0): this test holds a term used twice to first use, as before
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
s = ap.session
if s is None:
    ap.load(); app.processEvents(); s = ap.session
for t, dfn in (("MOC", "Mission Operations Center"), ("TLE", "Two-Line Element"), ("KSE", "Kestrel Space Element")):
    AM.add_manual(s, t, "Acronym", dfn, "", ("results", "list"))
AM.add_manual(s, "dBW", "Unit", "decibel watts", "", ("results", "list"))


def draft(name, extra=""):
    d = docxw.Doc()
    d.para("The KSE carries the payload at 3 dBW.")
    d.para("The Mission Operations Center (MOC) plans passes from each Two-Line Element (TLE) set.")
    d.para("Each Mission Operations Center (MOC) shift hands over at 0600." + extra)
    d.para("The Kestrel Space Element (KSE) weighs 40 kg.")
    p = os.path.join(EDIR, name); d.save(p)
    return p


v1 = draft("Kestrel_VolII_draft_v1.docx")
raw = open(v1, "rb").read()
dw = open_drafts(ap, v1, "Volume II"); app.processEvents()
kinds = [(f["term"], f["kind"]) for f in dw.rows]
check("the findings in reading order: KSE used before it is spelled out (para 1), TLE never used again (para 2), MOC "
      "spelled out again (para 3)", kinds == [("KSE", "before"), ("TLE", "once"), ("MOC", "again")], kinds)
check("a unit is never a first-use finding", not any(t == "dBW" for t, _k in kinds))
check("4.169.0 (NT4): a finding's commands, Fix and Leave as it is (the bar is the First use tab's)", [t for t, _f in dw.row_actions()][:2] == ["Fix", "Leave as it is"]
      and not hasattr(dw, "bar"), [t for t, _f in dw.row_actions()])
dw.list.setCurrentRow(0); dw.take(); app.processEvents()           # KSE: Fix (Enter)
dw.list.setCurrentRow(0); dw.leave(); app.processEvents()          # TLE: Leave as it is (L)
check("each answer moves on: one left", [f["term"] for f in dw.rows] == ["MOC"], [f["term"] for f in dw.rows])
dw.export_copy()                                                  # 4.233.0 (FT4)
with zipfile.ZipFile(dw.copy_path()) as z:
    xml = z.read("word/document.xml").decode()
check("the fix is a tracked change in the copy; the draft is not changed", "<w:ins " in xml and open(v1, "rb").read() == raw)
shared = os.path.join(ED.folder(LIST), FX.FILE)
data = json.load(open(shared, encoding="utf-8")) if os.path.isfile(shared) else {}
fx = [x for x in ((data.get("volumes") or {}).get("Volume II") or {}).get("findings") or [] if x.get("answer") == FX.FIX]   # 4.197.0 (FU4): format 2
check("the macros' file holds the volume's Fix answers, each with its edits", data.get("format") == 2 and [f["term"] for f in fx] == ["KSE"]
      and fx[0]["edits"][0]["find"] == "KSE" and fx[0]["edits"][0]["replace"] == "Kestrel Space Element (KSE)"
      and fx[0]["edits"][0]["context"][fx[0]["edits"][0]["at"]:].startswith("KSE"), data)
check("... and the later spelled-out place loses its words", fx and fx[0]["edits"][1]["find"] == "Kestrel Space Element (KSE)"
      and fx[0]["edits"][1]["replace"] == "KSE", fx)
dw.close()

v2 = draft("Kestrel_VolII_draft_v2.docx", " The TLE set is read daily.")
dw2 = open_drafts(ap, v2, "Volume II"); app.processEvents()
kinds2 = [(f["term"], f["kind"]) for f in dw2.rows]
check("the next draft asks only what is new: KSE (fixed before) and TLE (now used again) are not asked; MOC still is",
      kinds2 == [("MOC", "again")], kinds2)
dw2.export_copy()
check("... the Fix answered before goes into the new copy again", dw2.kept == 1 and os.path.isfile(dw2.copy_path())
      and "w:ins" in zipfile.ZipFile(dw2.copy_path()).read("word/document.xml").decode(), dw2.kept)
# 4.197.0 (FU4, his answer FUD1 "Either place, one set of answers"): an answer given on the Word form is read back
moc = next(f for f in dw2.report["findings"] if f["term"] == "MOC")
dw2.close()
with open(FX.word_path(LIST), "w", encoding="utf-8") as fh:
    json.dump({"format": 1, "volumes": {"Volume II": {"answers": {FX.key(moc): {"answer": "fixed", "at": "2999-01-01 00:00:00"}}}}}, fh)
dw2 = open_drafts(ap, v2, "Volume II"); app.processEvents()
data = json.load(open(shared, encoding="utf-8"))
check("4.197.0: MOC fixed in Word is read back: not asked again, the line says so, the shared file says fixed",
      dw2.rows == [] and dw2.from_word == 1 and "1 fixed in Word" in dw2.copy_line.text()
      and [x["answer"] for x in data["volumes"]["Volume II"]["findings"] if x["term"] == "MOC"] == ["fixed"],
      ([f["term"] for f in dw2.rows], dw2.copy_line.text()))
dw2.close()

import acrfix as F
r = F.check(v1, [("TLE", "Two-Line Element")], acronyms={"TLE"})
once = [f for f in r["findings"] if f["kind"] == "once"]
out = F.fix(v1, os.path.join(tmp, "once.docx"), once)
xml = zipfile.ZipFile(out).read("word/document.xml").decode()
import re
dels = "".join(re.findall(r"<w:delText[^>]*>([^<]*)</w:delText>", xml))
check("Fix on never used again: the words stay, (TLE) is a tracked deletion", dels.strip() == "(TLE)" and "Two-Line Element" in xml, dels)
w.close()
n = sum(checks)
print(f"QT FIRST USE 41550 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.exit(0 if n == len(checks) else 1)
