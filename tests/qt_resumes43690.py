"""4.369.0 (RP-1, open item 301), offscreen: the Resumes tab of Drafts on a made-up effort. It starts with the headings, then the
resumes; reads only when asked; shows every heading's words, cut to the row and whole in the panel; and keeps each answer until the
words it was given on change. Every person here is made up."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
A.DATA_DIR = os.path.join(tmp, "data")
import docx
import docversions as DV, effort as E, office_pdf as OP, resumecheck as RC, resumeheads as RH, workspace as W
OP.available = lambda: False
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
QMessageBox.warning = staticmethod(lambda *a, **k: None)
from skqt import design as D, docpicker, mainwin as MW, modes, resumeheadsview as RV

checks = []
P = lambda n: os.path.join(tmp, n)
SHOTS = os.environ.get("SK_SHOTS", "")


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


def resume(path, top, parts, style="Heading 2"):
    d = docx.Document()
    for t in top:
        d.add_paragraph(t)
    for h, body in parts:
        d.add_paragraph(h, style=style)
        for b in body:
            d.add_paragraph(b)
    d.save(path)
    return path


HEADS = ["Education", "Certifications", "Summary of Experience", "Clearance"]
LONG = [f"Led test campaign {n} for a made-up program, from planning through the final report and its review" for n in range(1, 9)]
FILES = {
    "Resume A": resume(P("Resume A.docx"), ("A. Example", "Program Manager"), [("Education", ["B.S., Mechanical Engineering, 2004"]),
                       ("Certifications", ["PMP, 2015"]), ("Summary of Experience", LONG), ("Clearance", [])]),
    "Resume B": resume(P("Resume B.docx"), ("B. Sample", "Chief Engineer"), [("Education", ["Coursework toward a BS"]),
                       ("Experience Summary", ["Joined the field in 2009"]), ("Clearance", ["Secret, active"])]),
    "Resume C": resume(P("Resume C.docx"), ("C. Fictional", "Test Lead"), [(h, [f"Words on {h.lower()}"]) for h in HEADS])}
bad = P("Resume D.docx"); open(bad, "wb").write(b"PK not a file"); FILES["Resume D"] = bad
TEMPLATE = resume(P("Blank.docx"), ("[Name]",), [(h, ["[Text]"]) for h in HEADS])

app = QApplication([]); D.apply(app)
cfg = P("config"); os.makedirs(cfg)
eff = P("Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
ws = W.Workspace(W.data_dir_for(path), "Kestrel")
lib, ids = DV.Library(ws.p("documents")), {}
for n, p in FILES.items():
    d, _v = lib.add(p, [{"x": n}], doc_name=n, role="reference", category="ours", draft=True); d["draft"] = True; ids[n] = d["id"]
lib.save()
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); w.go("resumes"); app.processEvents()
pg = w.resume_page


def shot(n):
    app.processEvents(); time.sleep(0.05); app.processEvents()
    if SHOTS:
        w.grab().save(os.path.join(SHOTS, n + ".png"))


def words():
    return [[pg.grid.item(r, c).text() for c in range(pg.grid.columnCount())] for r in range(pg.grid.rowCount())]


def click(b):
    QTest.mouseClick(b, Qt.LeftButton); app.processEvents()


def at(name, head):
    """A real click on the cell."""
    r, c = pg.grid.docs.index(ids[name]), HEADS.index(head) + 1 if head else 0
    pg.grid.scrollToItem(pg.grid.item(r, c)); app.processEvents()
    QTest.mouseClick(pg.grid.viewport(), Qt.LeftButton, Qt.NoModifier, pg.grid.visualItemRect(pg.grid.item(r, c)).topLeft() + QPoint(12, 12)); app.processEvents()


# ------------------------------------------------------------------ nothing yet
check("Resumes is a tab of Drafts, after Check a Draft", w._tab_keys[:3] == ["drafts", "audit", "resumes"] and w.stack.currentWidget() is pg, w._tab_keys)
check("with no headings it asks for the blank template first", pg.stack.currentWidget() is pg.no_heads)
shot("1_no_headings")
dlg = RV.open_headings(w, pg, TEMPLATE, run=False); dlg.show(); app.processEvents()
check("the template's headings are ticked", dlg.names() == HEADS and dlg.b_save.isEnabled(), dlg.rows())
if SHOTS:
    dlg.grab().save(os.path.join(SHOTS, "2_headings.png"))
dlg.list.setCurrentRow(3); click(dlg.b_up)
check("Move Up", dlg.names() == HEADS[:2] + ["Clearance", "Summary of Experience"], dlg.names())
click(dlg.b_down); dlg.add("Publications"); dlg.list.item(4).setCheckState(Qt.Unchecked)
check("one that is not ticked is not kept", dlg.names() == HEADS, dlg.names())
check("a file that is not a resume says why", dlg.read(bad) is False and "Resume D.docx" in dlg.says.text() and dlg.names() == HEADS, dlg.says.text())
dlg.save(); RV.shared(w)
check("they are kept in the Global Standards, and the template is not", [h["name"] for h in RH.load(cfg)] == HEADS and not any("Blank" in f for _r, _d, fs in os.walk(cfg) for f in fs))

w.go("drafts"); w.go("resumes"); app.processEvents()
check("then it asks for the resumes", pg.stack.currentWidget() is pg.no_files)
rows = pg.rows()
check("the window offers the Word files and PDFs on Documents", {r.name for r in rows} == set(FILES), [r.name for r in rows])
win = docpicker.window(pg, "resumes", rows, True, "Add"); check("... with a box beside each", win.many and len(win.shown()) == 4)
pg.add([ids[n] for n in FILES]); app.processEvents()
check("nothing is read until Read the Files", pg.stack.currentWidget() is pg.work and all(x.endswith("Not read yet") for r in words() for x in r[1:]), words())
check("... and none of it can be marked", not pg.panel.b_ok.isEnabled() and not pg.panel.b_change.isEnabled())
check("the count says so", pg.line.text().endswith("16 not read yet."), pg.line.text())
shot("3_not_read")

# ------------------------------------------------------------------ read
click(pg.b_read)
t = words()
check("each person by name and role", [r[0].split("\n")[:2] for r in t[:3]] == [["A. Example", "Program Manager"], ["B. Sample", "Chief Engineer"], ["C. Fictional", "Test Lead"]], [r[0] for r in t])
check("the words under a heading, not looked at yet", t[0][1] == "B.S., Mechanical Engineering, 2004\nNot looked at yet", t[0][1])
check("nothing under a heading, and a heading that is missing", t[0][4] == "Nothing under this heading" and t[1][2] == "Heading missing", (t[0][4], t[1][2]))
check("a heading close to a missing one is offered", t[1][3] == "Heading missing\nRenamed? Experience Summary", t[1][3])
check("a file that can't be read says so under its name, and the others are read", "could not be opened" in t[3][0] and all(x == "Not read yet" for x in t[3][1:]), t[3])
check("the count", pg.line.text() == "3 missing or empty, none need a change, 9 not looked at yet, 4 not read yet.", pg.line.text())

g = pg.grid
need = [max(g.itemDelegate().sizeHint(None, g.model().index(r, c)).height() for c in range(g.columnCount())) for r in range(4)]
check("every row is as tall as its words", all(g.rowHeight(r) >= need[r] for r in range(4)), ([g.rowHeight(r) for r in range(4)], need))
ls = g.itemDelegate().parts(g.model().index(0, 3), g.columnWidth(3) - 10)[0][0]
check("long words are cut to four lines, ending in ...", len(ls) == 4 and ls[-1].endswith("\u2026"), ls)
check("the columns fill the window", abs(sum(g.columnWidth(c) for c in range(5)) - g.viewport().width()) <= 6, [g.columnWidth(c) for c in range(5)])
at("Resume A", "Summary of Experience")
check("a click shows all of the words", pg.panel.text.toPlainText() == "\n".join(LONG) and pg.panel.head.text() == "A. Example, Program Manager: Summary of Experience", pg.panel.head.text())
shot("4_read")

# ------------------------------------------------------------------ his answers
at("Resume A", "Education"); click(pg.panel.b_ok)
check("OK is kept and the next open cell is picked", words()[0][1].endswith("\nOK") and pg.now()[1]["name"] == "Certifications", (words()[0][1], pg.now()[1]))
at("Resume B", "Education"); pg.panel.note.setText("degree not finished"); click(pg.panel.b_change)
check("Needs a Change says why", words()[1][1] == "Coursework toward a BS\nNeeds a Change: degree not finished", words()[1][1])
at("Resume B", "Certifications")
check("a missing heading can't be OK, but it can be Not Needed", not pg.panel.b_ok.isEnabled() and pg.panel.b_none.isEnabled())
click(pg.panel.b_none)
check("... and then it no longer counts as missing", words()[1][2] == "Heading missing\nNot Needed" and pg.line.text().startswith("2 missing or empty, 1 needs a change, 7 not"), (words()[1][2], pg.line.text()))
at("Resume B", "Summary of Experience")
check("Renamed? asks, with its words", pg.panel.b_same.isVisible() and pg.panel.text.toPlainText() == "Joined the field in 2009", pg.panel.text.toPlainText())
shot("5_renamed")
click(pg.panel.b_same)
check("Same Heading: the words are that heading's now, in this resume", words()[1][3] == "Joined the field in 2009\nNot looked at yet" and not pg.panel.b_same.isVisible() and pg.panel.b_not.isVisible(), words()[1][3])
click(pg.panel.b_not)
check("Not the Same puts it back", words()[1][3].startswith("Heading missing\nRenamed?"), words()[1][3])
at("Resume A", "Education"); click(pg.panel.b_ok)
check("the same answer again takes it back", words()[0][1].endswith("Not looked at yet"), words()[0][1])
click(pg.panel.b_ok)
at("Resume A", "Certifications"); click(pg.panel.b_ok)
shot("6_marked")

at("Resume C", "Education"); pg.panel.note.setFocus(); QTest.keyClicks(pg.panel.note, "year is missing"); at("Resume C", "Clearance")
check("a note typed and left without a button is kept, as Needs a Change", words()[2][1].endswith("Needs a Change: year is missing") and pg.now()[1]["name"] == "Clearance" and pg.panel.note.text() == "", (words()[2][1], pg.panel.note.text()))
QTest.keyClicks(pg.panel.note, "x"); click(pg.panel.b_ok)
check("... but OK is OK", words()[2][4].endswith("\nOK"), words()[2][4])
at("Resume C", "Clearance"); click(pg.panel.b_ok); at("Resume C", "Education"); click(pg.panel.b_change)
check("the same answer again, with the same note, takes it back", words()[2][1].endswith("Not looked at yet"), words()[2][1])
_open = open
def held(p, *a, **k):
    if str(p).endswith(RC.FILE):
        raise PermissionError("held")
    return _open(p, *a, **k)
RC.open = held
w.go("drafts"); w.go("resumes"); app.processEvents()
check("the effort's file held by another program: it says so, and never that there are no resumes", pg.stack.currentWidget() is pg.held)
del RC.open
click(pg.held.findChild(QPushButton)); check("... Try Again", pg.stack.currentWidget() is pg.work and len(words()) == 4)
dlg = RV.HeadingsDialog(w, pg); dlg.list.item(0).setText("Education and Training"); dlg.save()
check("a heading given another name keeps its place in the list, and its answers", [h["id"] for h in RH.load(cfg)] == [h["id"] for h in pg.heads] and RH.load(cfg)[0]["name"] == "Education and Training")
RH.save(cfg, pg.heads)

# ------------------------------------------------------------------ the next version
lib = DV.Library(ws.p("documents")).load()
v2 = resume(P("Resume A v2.docx"), ("A. Example", "Program Manager"), [("Education", ["B.S., Mechanical Engineering, 2004"]), ("Certifications", ["PMP, 2015, and CSEP"]),
            ("Summary of Experience", LONG), ("Clearance", ["Secret"])])
lib.add(v2, [{"x": "2"}], doc_id=ids["Resume A"], label="Draft 2"); lib.save()
w.go("drafts"); w.go("resumes"); app.processEvents()
check("a newer version is said, not read", "Newer version not read yet" in words()[0][0] and "1 resume has a newer version" in pg.line.text() and words()[0][2].endswith("OK"), (words()[0], pg.line.text()))
click(pg.b_read)
check("an answer stays while the words are the same", words()[0][1].endswith("\nOK"), words()[0][1])
check("... and is asked again when they change", words()[0][2] == "PMP, 2015, and CSEP\nChanged since it was marked OK", words()[0][2])
shot("7_new_version")

# ------------------------------------------------------------------ the row, a heading added, Excel
at("Resume C", None)
check("on the person: the file, the name shown and taking it out", [a.text() for a in pg.menu().actions() if a.text()] == ["Open the File", "Change the Name Shown...", "Take Out of This List..."])
pg.person("Test Lead"); check("the name shown", words()[2][0].startswith("Test Lead"), words()[2][0])
RH.save(cfg, RH.with_ids(RH.load(cfg), HEADS + ["Publications"])); pg.refresh(); app.processEvents()
check("a heading added later is Not read yet, never missing", words()[0][5] == "Not read yet", words()[0][5])
xl = pg.export(P("out.xlsx"))
import openpyxl
r = list(openpyxl.load_workbook(xl).active.iter_rows(values_only=True))
check("the Excel list: a row for each heading of each resume", len(r) == 1 + 4 * 5 and r[1][6] == "OK", (len(r), r[1]))

# ------------------------------------------------------------------ what the RFP asks for (RP-2)
from skqt import resumeasksview as AV
d0 = AV.open_asks(pg, run=False)
check("with no solicitation on Documents it says so, and items can be typed", d0.table.rowCount() == 0 and "No customer document" in d0.text.text() and d0.b_add.isEnabled(), d0.text.text())
RFP = P("Section L.docx"); d = docx.Document(); d.add_heading("L.4 Key Personnel", 1)
for x in ("The offeror shall provide a resume for each key person, not to exceed two (2) pages.",
          "The Program Manager shall have a bachelor's degree in engineering and ten (10) years of experience.",
          "The Program Manager shall hold a current PMP certification.", "All key personnel shall hold an active Secret clearance.",
          "Each resume shall include three references."):
    d.add_paragraph(x)
d.save(RFP)
lib = DV.Library(ws.p("documents")).load(); sol, _v = lib.add(RFP, DV.snapshot("Section L", A.typed_chunks(RFP)), doc_name="Section L", dtype="RFP"); lib.save()
dlg = AV.open_asks(pg, run=False); dlg.show(); app.processEvents()
got = {a["words"]: a for a in dlg.asks}
check("the customer's documents are read for it, not our resumes", {"PMP for the Program Manager", "Active Secret clearance", "References"} <= set(got) and all(a["from"].startswith("Section L") for a in dlg.asks), list(got))
check("the window says it can miss items, and shows the sentence", "can miss" in AV.SAYS and dlg.text.text().startswith("\u201cThe "), dlg.text.text())
if SHOTS:
    dlg.grab().save(os.path.join(SHOTS, "9_asks.png"))
row = [a["words"] for a in dlg.asks].index("References")
dlg.table.setCurrentCell(row, 0); dlg.head.setCurrentIndex(dlg.head.findText("Publications")); dlg._put()
check("put under a heading", dlg.table.item(row, 1).text() == "Publications")
pages = next(i for i, a in enumerate(dlg.asks) if "page" in a["words"]); dlg.table.item(pages, 0).setCheckState(Qt.Unchecked)
pmp = [a["words"] for a in dlg.asks].index("PMP for the Program Manager"); dlg.table.item(pmp, 0).setText("PMP, current"); dlg.table.item(row, 0).setText("  ")
check("reworded; emptied words come back", dlg.asks[pmp]["words"] == "PMP, current" and dlg.table.item(row, 0).text() == "References")
click(dlg.b_add); dlg.table.setCurrentCell(0, 0); dlg.table.item(dlg.table.rowCount() - 1, 0).setText("A photograph")
check("nothing is kept before Save", pg.store.asks == [] and RC.Store(ws).asks == [])
pg.keep_asks(dlg.kept()); app.processEvents()
hh = pg.grid.horizontalHeader()
check("each heading says what the RFP asks for there", pg.grid.horizontalHeaderItem(2).text() == "Certifications\nRFP: PMP, current" and hh.height() >= hh.tall() and "RFP: PMP, current" in hh.parts(2, 300)[1][0], pg.grid.horizontalHeaderItem(2).text())
check("... and what has no heading is said below the table", pg.also.isVisible() and pg.also.text().endswith("A photograph."), pg.also.text())
at("Resume A", "Certifications"); check("... and beside the cell's words", pg.panel.asks.isVisible() and pg.panel.asks.text() == "The RFP asks for: PMP, current", pg.panel.asks.text())
shot("10_asks_on")
again = AV.open_asks(pg, run=False)
check("opened again: his list as he left it, nothing found twice", [(a["words"], a["on"], a["new"]) for a in again.asks] == [(a["words"], a["on"], False) for a in pg.store.asks] and not again.asks[pages]["on"], again.asks)
lib = DV.Library(ws.p("documents")).load(); d.add_paragraph("Each resume shall include a list of publications."); d.save(P("L2.docx"))
lib.add(P("L2.docx"), DV.snapshot("Section L", A.typed_chunks(P("L2.docx"))), doc_id=sol["id"], label="Amendment 1"); lib.save()
new = [a["words"] for a in AV.open_asks(pg, run=False).asks if a["new"]]
check("what an amendment adds is marked New", new == ["Publications"], new)
ctx = w.finalcheck_page.whole_context([], {})
check("the Submission Check counts the same cells", ctx["resumes"] == RC.counts(pg.store.files, pg.heads), ctx.get("resumes"))
import finalcheck as FC
ln = next(x for x in FC.whole(ctx)["lines"] if x["check"] == "Resumes")
check("... and its line opens the Resumes tab", ln["open"] in w.pages and ln["detail"] == pg.line.text(), ln)
RC.open = held; c1 = w.finalcheck_page.whole_context([], {})["resumes"]; del RC.open
load, RH.load = RH.load, lambda _c: []; c2 = w.finalcheck_page.whole_context([], {})["resumes"]; RH.load = load
check("... and says so when the file or the headings can't be read", isinstance(c1, str) and isinstance(c2, str) and c1 != c2, (c1, c2))
# 4.371.0: a typed note is not lost when the page is drawn again, and never changes an answer already given
from PySide6.QtTest import QTest
def typed(name, head, words_):
    at(name, head); pg.panel.note.clear(); QTest.keyClicks(pg.panel.note, words_); app.processEvents()
def held_as(name, head):
    c = RC.cell(RC.Store(ws).of(ids[name]), next(h for h in pg.heads if h["name"] == head)); return c["mark"], c["note"]
first = pg.heads[0]["name"]
at("Resume A", first)
RC_f, RC_h = pg.now(); pg._fresh().mark(RC_f["doc"], RC_h["id"], RC.OK, "", ""); pg.refresh()
typed("Resume A", first, "spell out B.S."); at("Resume C", first)
check("a note typed on an OK cell is kept, and it stays OK", held_as("Resume A", first) == (RC.OK, "spell out B.S."), held_as("Resume A", first))
p_ = P("Resume E.docx"); docx.Document().save(p_)
lib = DV.Library(ws.p("documents")).load(); e_, _v = lib.add(p_, [{"x": "e"}], doc_name="Resume E", role="reference", category="ours"); lib.save()
typed("Resume C", first, "year is missing"); pg.add([e_["id"]]); app.processEvents()
check("a note typed and not yet left is kept when a resume is added", held_as("Resume C", first)[1] == "year is missing", held_as("Resume C", first))
pg.take_out(e_["id"])
at("Resume C", None)
pg.take_out(ids["Resume D"]); check("taken out; the document stays", len(words()) == 3 and DV.Library(ws.p("documents")).load().doc(ids["Resume D"]) is not None)
w.resize(1024, 680); app.processEvents(); at("Resume C", "Education"); shot("8_small")
check("a small window: the main button and the answers are on the screen", all(not b.visibleRegion().isEmpty() and b.mapTo(w, QPoint(0, b.height())).y() <= w.height() for b in (pg.b_read, pg.panel.b_ok)),
      [b.mapTo(w, QPoint(0, b.height())).y() for b in (pg.b_read, pg.panel.b_ok)])
# 4.371.0, found on the PC: Size 150% in a 1024 by 700 window is this many points; the note box wrapped to a line half cut off
w.resize(683, 467); app.processEvents(); app.processEvents(); at("Resume C", "Education"); app.processEvents(); app.processEvents(); shot("9_size150")
pn = pg.panel; low = pn.note.mapTo(pn, QPoint(0, pn.note.height())).y()
check("Size 150%: the note box is whole under the answers", pn.note.y() > pn.b_ok.y() and low <= pn.height() and pn.note.height() >= pn.note.minimumSizeHint().height(), (pn.note.y(), low, pn.height()))
n = sum(checks)
print(f"QT_RESUMES {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
w.close()
import hangguard
hangguard.end(0 if n == len(checks) else 1)
