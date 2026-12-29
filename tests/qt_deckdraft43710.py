"""4.371.0 (D91, D93), offscreen: a PowerPoint deck is a Deliverable Draft (his words of 2026-12-28 19:37 MT: "Decks can
definitely be deliverables and frequently are"): Documents takes one, Copy Review's job counts it, the pages that read
Word leave it alone and say why, Acronyms reads it as a document. The chooser says which row is a deck, and closing Add a
File From This PC... leaves the page as it was. Fictional (Kestrel)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import deckfix, docversions as DV, docxw, donefacts as DF, draftoffer as DO, draftread as DR, draftvols as DVL, effort as E, standboard as SB, techdeck as TK, toollists as TL
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import acrdoclist as AL, acrselect as AS, design as theme, docpicker as DP
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg); ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
deck = os.path.join(tmp, "in", "Kestrel Review.pptx"); deckfix.make(deck)
TK.figures = lambda *_a, **_k: []
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1400, 900); w.show(); w.open_effort("Kestrel"); app.processEvents()
lib = DV.Library(w.ws.p("documents")).load()
check("a deck can be a draft, a PDF cannot", DVL.can_draft("a.PPTX") and DVL.can_draft("a.docx") and not DVL.can_draft("a.pdf"))
w.go("draftacr"); app.processEvents(); w.go("library"); app.processEvents()      # First Use was open before, with nothing to read
check("First Use with no draft says so", w.draftacr_page.empty.isVisibleTo(w.draftacr_page))
d, how = DO.file_draft(lib, deck)
lib = DV.Library(w.ws.p("documents")).load(); d = lib.doc(d["id"])
d["volume"] = "Kestrel Review"; lib.save()
check("filed as a draft", how == "added" and d["draft"] and DVL.can_mark(lib, d) and DVL.deck_draft(lib, d))
rows = DVL.drafts(w.ws, None)
mine = [r for r in rows if r.get("doc") == d["id"]]
check("it is a draft with a deck and no Word file", len(mine) == 1 and mine[0]["file"] is None and mine[0]["deck"].endswith(".pptx"), rows)
check("no draft reader takes it", DR.jobs(w.ws, None) == [])
check("a page that reads Word says why it is not read", "PowerPoint deck" in DVL._why_not(mine[0]))
b = SB.board(w.ws, LIST)
te, fm = SB.every(b).get("techedit"), SB.every(b).get("formatting")
check("Overview: its technical edit is a job of its own", te and [k["go"].get("doc") for k in te["kids"]] == [d["id"]], te)
check("... and Check a Draft and the page count do not ask for it", not (fm or {}).get("kids") and not b["pages"], (fm, b["pages"]))
f = DF._acronyms(w.ws, LIST, None)
check("Acronyms' two lines about Word drafts do not apply", f["scanned"].get("none") and f["firstuse"].get("none"), f)
w.rail_go("acronyms"); app.processEvents()
TL.add(w.ws, "acronyms", [d["id"]])
pg = w.acronym_page
if pg.session is not None:
    check("Acronyms reads it as a document, not as a draft", any(p.endswith(".pptx") for p in AL.paths(pg)) and AL.volumes(pg) == [], (AL.paths(pg), AL.volumes(pg)))

# found on the PC: what Documents and First Use say once a deck is the only draft
import nextstep as NS
fu = w.draftacr_page
step = NS.after_add({d["id"]: ["draft"]}, {d["id"]})
w.library_page.lib = DV.Library(w.ws.p("documents")).load()
check("Documents: the next step is its acronyms, and Acronyms offers the deck to read", step[2] == ("page", "acronyms") and any(p.endswith(".pptx") for _k, _n, p in AS.files(pg)), step)
w.go("draftacr"); app.processEvents()
check("First Use: the draft is a deck, not No Drafts to Read Yet", fu.deck_empty.isVisible() and not fu.empty.isVisible() and "PowerPoint deck" in fu.deck_empty.title.text(), (fu.empty.isVisible(), [dict(r) for r in fu.rows]))
from PySide6.QtWidgets import QPushButton
fu.deck_empty.findChild(QPushButton).click(); app.processEvents()
check("... and its button opens Copy Review", w.techedit_page.isVisible())

# the edited copy made in PowerPoint, added as the next draft from Copy Review
import shutil, techdeck
w.rail_go("techedit"); app.processEvents(); t = w.techedit_page; t.refresh(); app.processEvents()
on = mine[0]["deck"]; copy = os.path.splitext(on)[0] + " - edited 2026-12-28.pptx"
from pptx import Presentation
p = Presentation(on); p.core_properties.title = "edited"; p.save(copy)
t.draft.setCurrentIndex(t.draft.findData(on)); app.processEvents()
SAID = []; toast = w.toast; w.toast = lambda s, *a, **k: (SAID.append(s), toast(s, *a, **k))[1]
from skqt import editedoffer
editedoffer.show(t); got = editedoffer.file(t); app.processEvents()
check("the edited deck is the draft's next version, and no word that Acronyms checks it", got and got[0]["id"] == d["id"] and SAID and "is on Documents." in SAID[-1] and "Acronyms" not in SAID[-1], (got and got[1], SAID))
w.toast = toast

# with a Word draft of the same name beside it
docx = os.path.join(tmp, "in", "Kestrel Review.docx"); x = docxw.Doc(); x.heading("1 Kestrel", 1); x.para("The the KTV flies."); x.save(docx)
lib = DV.Library(w.ws.p("documents")).load()
d2, _ = lib.add(docx, [{"x": "The the KTV flies."}], role="reference", category="ours", draft=True); d2["draft"], d2["volume"] = True, "Volume I"; lib.save()
lib.doc(d["id"])["volume"] = "Volume I"; lib.save()
check("a deck and a Word file of one volume: the Word draft keeps the volume's name", {r["volume"]: bool(r["file"]) for r in DVL.drafts(w.ws, None)} == {"Volume I": True, "Volume I (PowerPoint)": False})
b = SB.board(w.ws, LIST)
check("both are drafts to edit; only the Word one is checked for format", len(SB.every(b)["techedit"]["kids"]) == 2 and len(SB.every(b)["formatting"]["kids"]) == 1)
check("Acronyms waits for the Word draft alone", "none" not in DF._acronyms(w.ws, LIST, None)["scanned"])
w.library_page.refresh(); w.rail_go("techedit"); app.processEvents()
t = w.techedit_page; t.refresh(); app.processEvents()
words = [t.draft.itemText(i) for i in range(t.draft.count())]
check("the chooser says which row is a deck", sum("PowerPoint" in s for s in words) == 1 and next(s for s in words if "PowerPoint" in s).startswith("Kestrel Review"), words)

# D93: Add a File From This PC..., closed without a file
i = next(i for i in range(t.draft.count()) if (t.draft.itemData(i) or "").endswith(".docx"))
t.draft.setCurrentIndex(i); app.processEvents()
w.finish_line.refresh(); app.processEvents()
before = (t.draft.currentData(), w.finish_line.isVisible(), w.finish_line.text())
seen = []
QFileDialog.getOpenFileNames = staticmethod(lambda *a, **k: (seen.append((t.draft.currentData(), w.finish_line.isVisible())), ([], ""))[1])
fills = []
real = t.fill; t.fill = lambda *a, **k: (fills.append(t.draft.currentData()), real(*a, **k))[1]
at = next(i for i in range(t.draft.count()) if t.draft.itemData(i, DP.IS_ADD))
t.draft.setCurrentIndex(at); t.draft.activated.emit(at); app.processEvents()
w.finish_line._paused(); app.processEvents()
check("closed without a file: the draft and its done line are as before", (t.draft.currentData(), w.finish_line.isVisible(), w.finish_line.text()) == before and before[1] and "done" in before[2], (before, w.finish_line.text()))
check("... and the page last filled for that draft, not for none", fills and fills[-1] == before[0], fills)
print("TEST_OK" if all(checks) else "TEST_FAILED", f"{sum(checks)}/{len(checks)}", flush=True)
import hangguard
hangguard.end(0 if all(checks) else 1)
