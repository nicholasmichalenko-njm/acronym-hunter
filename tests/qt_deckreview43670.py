"""4.367.0 (LD-2, open item 300): Copy Review reads a PowerPoint deck, offscreen: picked like a Word draft, findings by slide,
answers kept, what is open written for PowerPoint, no edited copy made here, the deck only read. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


app = QApplication([]); theme.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
import json
import deckfix, techdeck as TK, techword as TW, effort as E, editednext as EN
from skqt import mainwin as MW, deckreview as DK

EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
path = os.path.join(tmp, "in", "Kestrel Review.pptx"); at = deckfix.make(path)
before = open(path, "rb").read()
TK.figures = lambda deck, _p, say=None: [dict(f, how="picture", text="Telemtry", para=f["i"], data=deckfix.picture().getvalue()) for f in deck["pictures"]]

w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); w.rail_go("techedit"); app.processEvents()
pg = w.techedit_page
pg.add_files([path]); app.processEvents()
check("a deck is taken, and the button says no copy is made of one", pg.draft.currentData() == path and not pg.b_copy.isEnabled() and pg.b_copy.toolTip() == DK.NO_COPY)
check("Readability stays Word only", path not in w.readability_page.extra_files)
pg.run(); app.processEvents()
rules = {f["rule"] for f in pg.found}
check("Review reads it by slide", {"doubled", "passive", "fig_spelling"} <= rules, sorted(rules))
rows = [[pg.t.item(r, c).text() for c in range(6)] for r in range(pg.t.rowCount())]
check("the list says the slide", any(r[4].startswith("Slide 2 (hidden)") for r in rows) and any(r[4] == "Slide 3, notes" for r in rows), sorted({r[4] for r in rows}))
check("what starts off for slides is not there", "numbers_small" not in rules)
fig = next(f for f in pg.found if f["rule"] == "fig_spelling")
check("a picture's word, on its slide", fig["section"].startswith("Slides 4 and 5: ") and fig["slide"] == 4 and fig["figure"].endswith("on slide 4"), (fig["section"], fig["figure"]))
two = [f for f in pg.found if f["rule"] == "passive"][:1] + [f for f in pg.found if f["rule"] == "customer_terms"][:1]
pg.mark("Accepted", two[:1]); pg.mark("Skipped", two[1:]); app.processEvents()
check("accepted: still no copy, and it says why", not pg.b_copy.isEnabled() and pg.make_copy() is None and EN.copies(path) == [])
folder = pg.fixes_folder(); got = json.load(open(os.path.join(folder, TW.OPEN), encoding="utf-8"))["drafts"][os.path.basename(path)]["open"]
check("PowerPoint gets what is open, with its place: the accepted one still, not the skipped one",
      any(r["rule"] == "passive" and r["slide"] == 5 and r["shape"] == at["last"][1] for r in got) and not any(r["rule"] == "customer_terms" and r["hit"] == two[1]["hit"] for r in got) if len(two) == 2 else False, got)
check("the deck itself is as it was", open(path, "rb").read() == before)
pg.run(); app.processEvents()
check("the answers are kept for the next review", list(pg.status.values()).count("Accepted") == 1 and sum(pg.before.values()) == 1, (pg.status, pg.before))
import slideset as SL
SL.set_slides(cfg, "passive", False, w.ws); pg.run(); app.processEvents()
check("a rule turned off for slides on Rules is not read", "passive" not in {f["rule"] for f in pg.found})

names = ["Kestrel Review - edited 2026-12-28.pptx"] + [f"Kestrel Review - edited 2026-12-28 ({n}).pptx" for n in (2, 10)]   # the names SKP_TcStart gives
made = [os.path.join(tmp, "in", n) for n in names]
for c in made:
    deckfix.make(c)
check("the copy PowerPoint makes is known as the deck's copy, the last one made offered", all(map(EN.is_copy, made)) and EN.copies(path) == made, EN.copies(path))
check("... and a Word file's needs its time, as before", not EN.is_copy("Kestrel Review - edited 2026-12-28.docx") and EN.is_copy("Kestrel Review - edited 2026-12-28 1012.docx"))
doc = os.path.join(tmp, "in", "Kestrel Review.docx"); open(doc, "wb").close()
check("... not as a Word file's of the same name, or a workbook's", EN.copies(doc) == [] and EN.copies(doc[:-5] + ".xlsx") == [])
one = os.path.join(tmp, "in", "Kestrel Review - edited 2026-12-28 (1).pptx"); deckfix.make(one)
real = os.listdir
for flip in (False, True):                                            # whatever order the folder lists them in
    os.listdir = lambda p, r=flip: sorted(real(p), reverse=r)
    check("a copy with (1) comes after the one with no number", EN.copies(path)[:2] == [made[0], one], EN.copies(path))
os.listdir = real

w.close()
print(f"QT DECK REVIEW {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
