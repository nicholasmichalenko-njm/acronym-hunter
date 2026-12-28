"""4.359.0 offscreen (RL-C, open item 275; W17: two marked-up PDFs and a late Word file on one draft, one list, both sides of
the conflict together, each decided; his picks 2026-12-27: "Accepted edits go into one Word copy", "Keep it as To Do until
marked done"). Walked by clicks and keys. Fictional content (Kestrel)."""
import hashlib, os, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["AH_TEST"] = "1"; os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import docintake as DI, docversions as DV, draftvols as DVO, effort as E, effortfolders as EF, redlinedoc as RD, redlinemarks as RM, workspace as W
from _redlinekit import docx, ins, p, r
from lxml import etree
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
import hangguard
hangguard.arm("QT REVIEWERS 43590")

oops = []
sys.excepthook = lambda k, v, tb: (oops.append(v), sys.__excepthook__(k, v, tb))
checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
S = os.path.join(A.BASE_DIR, "test_samples", "comments")
sha = lambda x: hashlib.sha256(open(x, "rb").read()).hexdigest()   # noqa: E731
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg); loose = os.path.join(tmp, "loose"); os.makedirs(loose)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
ws = W.Workspace(W.data_dir_for(LIST), "Kestrel")
D1 = os.path.join(loose, "Kestrel Volume I.docx"); shutil.copy2(os.path.join(S, "C01_prose.docx"), D1)
PDF1 = os.path.join(loose, "Volume I, first reviewers.pdf"); shutil.copy2(os.path.join(S, "C01_prose_commented.pdf"), PDF1)


def reviewer_pdf(out, words, name, note, color=(1, .8, 0)):
    """A second reviewer's PDF: a highlight with a note, and a cross-out, on the plain PDF of the draft."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as R, ctypes
    d = pdfium.PdfDocument(os.path.join(S, "C01_prose.pdf")); pg = d[0]; tp = pg.get_textpage()
    text = tp.get_text_range()
    for w_, kind, says in words:
        at = text.index(w_)
        bs = [tp.get_charbox(k) for k in range(at, at + len(w_)) if not text[k].isspace()]
        l, b, rr, t = min(x[0] for x in bs), min(x[1] for x in bs), max(x[2] for x in bs), max(x[3] for x in bs)
        an = R.FPDFPage_CreateAnnot(pg.raw, kind)
        q = R.FS_QUADPOINTSF(l, t, rr, t, l, b, rr, b); R.FPDFAnnot_AppendAttachmentPoints(an, ctypes.byref(q))
        rc = R.FS_RECTF(l, t, rr, b); R.FPDFAnnot_SetRect(an, ctypes.byref(rc))
        for k, v in ((b"T", name), (b"Contents", says), (b"M", "D:20261221100000")):
            buf = ctypes.create_string_buffer((v + "\0").encode("utf-16-le")); R.FPDFAnnot_SetStringValue(an, k, ctypes.cast(buf, ctypes.POINTER(R.FPDF_WCHAR)))
        R.FPDFPage_CloseAnnot(an)
    d.save(out); d.close()
    return out


import pypdfium2.raw as PR
T = [q.text() for q in RD.Doc(D1).paras]
PDF2 = reviewer_pdf(os.path.join(loose, "Volume I RO.pdf"), [("shall be", PR.FPDF_ANNOT_HIGHLIGHT, "Keep this. The customer uses it."), ("quarterly" if "quarterly" in " ".join(T) else "monthly", PR.FPDF_ANNOT_STRIKEOUT, "")], "Rita Okafor", "")
# Tom's late copy, in Word: a tracked replacement on the same words, and a comment
LATE = os.path.join(loose, "Volume I TA.docx")
doc = RD.Doc(D1)
import redlinewrite as RW
n = next(i for i, t in enumerate(T) if "shall be" in t)
s = T[n].index("shall be")
RW.tracked(D1, [{"kind": "Replace", "para": n, "s": s, "e": s + 8, "words": "shall be", "new": "is", "note": "", "author": "Tom Alvarez", "date": "2026-12-26T09:00:00Z", "group": ""},
                {"kind": "Comment", "para": 0, "s": 0, "e": len(T[0]), "words": T[0], "new": "", "note": "Shorter title?", "author": "Tom Alvarez", "date": "2026-12-26T09:05:00Z", "group": ""}], LATE)
lib = DV.Library(ws.p("documents")).load()
did = lib.add(D1, DI.read(D1), doc_name="Volume I, Technical", role="reference")[0]["id"]
lib = DV.Library(ws.p("documents")).load(); lib.set_category(did, "ours"); lib = DV.Library(ws.p("documents")).load(); DVO.set_draft(lib, lib.doc(did))

app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1600, 950); w.show()
said = []; real = w.status; w.status = lambda t, *a, **k: (said.append(t), real(t, *a, **k))[1]
w.open_effort("Kestrel"); app.processEvents()
w.go("markups"); app.processEvents()
pg = w.markups_page
seen = lambda x: x.isVisibleTo(w)   # noqa: E731
check("the draft's page is open beside an empty list", pg.reviews is not None and seen(pg.page_view) and "shall be" in pg.page_view.document().toPlainText() and seen(pg.none) and not seen(pg.list))
check("... with one way in: Add a Reviewed Copy", not seen(pg.b_add) and not seen(pg.b_export) and pg.none.title.text() == "No comments yet")
before = {x: sha(os.path.join(loose, x)) for x in os.listdir(loose)}
pg.add_copies([PDF1, PDF2]); app.processEvents()
row = lambda who, words: next(x for x in pg.reviews.rows() if x["author"] == who and x["words"].strip() == words)   # noqa: E731
check("two marked-up PDFs, one list", pg.reviews.counts()["all"] == 21 and len(pg.reviews.people()) == 4 and seen(pg.list), (pg.reviews.counts(), pg.reviews.people()))
check("... the line over it says how many, from how many, and what is left", pg.head.text() == "21 comments from 4 reviewers, 21 to decide", pg.head.text())
check("... and the page says what came in", "19 comments from" in pg.say.text() and "2 comments from Rita Okafor added." in pg.say.text(), pg.say.text())
check("the copies are kept with the effort, the reviewers' files as they were", sorted(os.listdir(pg.kept_in())) == sorted([os.path.basename(PDF1), os.path.basename(PDF2)])
      and before == {x: sha(os.path.join(loose, x)) for x in os.listdir(loose)}, os.listdir(pg.kept_in()))
pg.add_copies([PDF1]); app.processEvents()
check("the same copy again adds nothing", "already on this list" in pg.say.text() and pg.reviews.counts()["all"] == 21, pg.say.text())
from effortrec import Record
real_save, undos = Record.save, len(pg.reviews._undo)


def refuse(self, *a, **k):
    raise OSError(28, "full")


Record.save = refuse
try:
    pg.add_copies([LATE]); app.processEvents()
finally:
    Record.save = real_save
check("a copy whose comments could not be saved adds nothing, and Undo has nothing of it", "nothing of it was added" in pg.say.text() and pg.reviews.counts()["all"] == 21
      and len(pg.reviews.copies()) == 2 and len(pg.reviews._undo) == undos, (pg.say.text(), pg.reviews.counts()))
pg.add_copies([LATE]); app.processEvents()
check("a late Word copy joins the same list", pg.reviews.counts()["all"] == 23 and "2 comments from Tom Alvarez added." in pg.say.text(), (pg.reviews.counts(), pg.say.text()))
marcus, rita, tom = row("Marcus Reyes", "shall be"), row("Rita Okafor", "shall be"), row("Tom Alvarez", "shall be")
g = next(g for g in pg.reviews.groups() if any(x["id"] == rita["id"] for x in g))
check("all three on the same words are together", {x["author"] for x in g} == {"Marcus Reyes", "Rita Okafor", "Tom Alvarez"}, [x["author"] for x in g])
it = pg.list.item_of(rita["id"])
from skqt import commentlist as CL
check("... under a line that says so", CL.head(it.data(Qt.UserRole)) == "3 reviewers on the same words")
tint = lambda cid: next((q.tint for ln in pg.page_view.lines.values() for q in ln.pieces if q.note == cid), None)   # noqa: E731
from skqt import markupspage as MP
check("every marked place is lit on the page, the same words in a color of their own", MP.SAME in {q.tint for ln in pg.page_view.lines.values() for q in ln.pieces if rita["id"] in q.on}
      and any(q.tint == MP.UNDECIDED for ln in pg.page_view.lines.values() for q in ln.pieces))


def click(what, cid):
    """A press on a link of a comment, by the mouse."""
    it = pg.list.item_of(cid); lw = pg.list.list; lw.scrollToItem(it); app.processEvents()
    rc = lw.visualItemRect(it); de = lw.itemDelegate(); i = lw.indexFromItem(it); d = de.doc(i, rc.width()); lay = d.documentLayout()
    hit = next((QPoint(x, y) for y in range(0, rc.height(), 3) for x in range(0, rc.width(), 4) if lay.anchorAt(QPointF(x, y)) == f"{what}:{cid}"), None)
    if hit is None:
        return False
    QTest.mouseClick(lw.viewport(), Qt.LeftButton, Qt.NoModifier, rc.topLeft() + hit); app.processEvents()
    return True


state = lambda cid: pg.reviews.state(pg.reviews.get(cid))   # noqa: E731
check("Accept on Tom's edit", click("accept", tom["id"]) and state(tom["id"]) == "Accepted", state(tom["id"]))
check("... the two that clash are rejected, and say whose was accepted", {pg.reviews.get(x["id"])["reason"] for x in (marcus, rita)} == {"Tom Alvarez's edit accepted instead"}
      and CL.said(pg.reviews.get(rita["id"]), state(rita["id"])) == "Rejected: Tom Alvarez's edit accepted instead")
line = pg.page_view.document().findBlockByNumber(pg.page_view.block_of[n]).text()
check("... and the page shows the edit", "shall be is" in line, line)
pg.b_undo.click(); app.processEvents()
check("Undo", [state(x["id"]) for x in (marcus, rita, tom)] == ["To Decide"] * 3)
pg.list.pick(rita["id"]); QTest.keyClick(pg.list.list, Qt.Key_A); app.processEvents()
check("A accepts from the keyboard: a note is To Do, and clashes with nothing", [state(x["id"]) for x in (marcus, rita, tom)] == ["To Decide", "To Do", "To Decide"])
menu = pg._who_menu(rita["id"])
check("who does it is there to give, not asked for", [a.text() for a in menu.actions() if a.text()][-1] == "Someone Else..." and not pg.reviews.get(rita["id"])["owner"])
pg.give(rita["id"], "Dana Whitlock")
check("... and shows on the comment", ("who", "Dana Whitlock") in CL.acts(pg.reviews.get(rita["id"]), "To Do"))
pill = lambda t: next(pg.flow.itemAt(i).widget() for i in range(pg.flow.count()) if pg.flow.itemAt(i).widget().text().startswith(t) and seen(pg.flow.itemAt(i).widget()))   # noqa: E731
texts = [pg.flow.itemAt(i).widget().text() for i in range(pg.flow.count()) if seen(pg.flow.itemAt(i).widget())]
check("the filters: All, To Decide, To Do, Same Words and each reviewer", texts[:4] == ["All", "To Decide", "To Do (1)", f"Same Words ({pg.reviews.counts()['same']})"] and set(texts[4:]) == set(pg.reviews.people()), texts)
pill("To Do").click(); app.processEvents()
check("To Do shows the note", rita["id"] in pg.list.order() and all(any(state(x["id"]) == "To Do" for x in g) for g in pg.list.groups))
check("Mark Done", click("done", rita["id"]) and state(rita["id"]) == "Done")
pill("Rita Okafor").click(); app.processEvents()
check("one reviewer's comments", all(any(x["author"] == "Rita Okafor" for x in g) for g in pg.list.groups) and pg.list.groups)
pill("All").click(); app.processEvents()

# clicks between the page and the list
pg.list.pick(tom["id"]); QTest.keyClick(pg.list.list, Qt.Key_Return); app.processEvents()
check("a comment gone to is lit on the page", pg.page_view.lit == tom["id"])
bl = pg.page_view.document().findBlockByNumber(pg.page_view.block_of[n]); c = pg.page_view.textCursor()
a, b = pg.page_view.lines[n].spans(rita["id"])[0]; c.setPosition(bl.position() + a + 3); pg.page_view.setTextCursor(c); app.processEvents()
pg.list.now = ""
pt = pg.page_view.cursorRect(c).center()
QTest.mouseClick(pg.page_view.viewport(), Qt.LeftButton, Qt.NoModifier, pt); app.processEvents()
first = pg.list.now
check("a click on a lit place goes to its comment on the list", first in {x["id"] for x in g}, first)
QTest.mouseClick(pg.page_view.viewport(), Qt.LeftButton, Qt.NoModifier, pg.page_view.cursorRect().center()); app.processEvents()
check("... and again to the next one on the same words", pg.list.now in {x["id"] for x in g} and pg.list.now != first)

# rejecting, with and without a reason
check("Reject asks for nothing", click("reject", marcus["id"]) and state(marcus["id"]) == "Rejected")
QInputDialog.getText = staticmethod(lambda *a, **k: ("It is the customer's wording", True))
check("... Say Why is there to give one", click("why", marcus["id"]) and pg.reviews.get(marcus["id"])["reason"] == "It is the customer's wording")
check("Change opens it again", click("open", marcus["id"]) and state(marcus["id"]) == "To Decide")

# every one decided, then the copy
click("accept", tom["id"])
for x in list(pg.reviews.rows()):
    if state(x["id"]) == "To Decide":
        pg.decide(x["id"], "Accept" if x["kind"] != "Comment" or x["author"] == "Tom Alvarez" else "Reject")
check("each decided", pg.reviews.counts()["open"] == 0 and "all decided" in pg.head.text(), pg.head.text())
newest = lambda: DV.Library(w.ws.p("documents")).load().path_of(DV.Library(w.ws.p("documents")).load().doc(did)["versions"][-1])   # noqa: E731
was = sha(newest())
pg.b_export.click(); app.processEvents()
res = pg.last
check("Export to Word: one dated copy in the Redlines folder", res and os.path.dirname(res["path"]) == EF.folder(w.effort_path, "redlines", make=False) and "reviewer edits" in res["path"], res)
check("... the draft is not changed, and with the changes taken back the copy is the draft", sha(newest()) == was and res["differences"] == [] and "it is your draft, word for word" in pg.say.text(), (res["differences"][:3], pg.say.text()))
back = RM.read_back(res["path"])
check("... each under the reviewer's own name", ("Tom Alvarez", "is") in back["inserted"] and {"Rita Okafor", "Tom Alvarez"} <= {c["author"] for c in back["comments"]}, (back["inserted"], [c["author"] for c in back["comments"]]))
check("... every accepted one is in it", not res["not_placed"], [(x["author"], x["kind"], x["words"]) for x in res["not_placed"]])

# the next draft
click("open", tom["id"]); pg.decide(rita["id"], "Accept")
T2 = [t for t in T]; T2[n] = T2[n].replace("shall be", "will be")
D2 = docx(os.path.join(loose, "Kestrel Volume I v2.docx"), "".join(p(t.replace("&", "&amp;")) for t in T2))
lib = DV.Library(w.ws.p("documents")).load(); lib.add(D2, DI.read(D2), doc_id=did)
w.go("home"); w.go("markups"); app.processEvents()
rows = pg.reviews.rows()
check("the next draft lists what is left, marked with the draft it came from", rows and all(x["from"] == "Draft 1" and pg.reviews.state(x) in ("To Decide", "To Do") for x in rows), [(x["from"], pg.reviews.state(x)) for x in rows])
check("... and those whose words are gone under a line of their own", [x["author"] for x in rows if x["at"] is None] and any(pg.list.list.item(i).data(Qt.UserRole) == "Not found in this draft" for i in range(pg.list.list.count())))
check("the draft before is there to look at", [pg.pick_ver.itemText(i) for i in range(pg.pick_ver.count())] == ["Draft 2", "Draft 1"] and seen(pg.pick_ver))
pg.pick_ver.setCurrentIndex(1); pg.pick_ver.activated.emit(1); app.processEvents()
check("... and only to look at", pg.reviews.look_only and pg.reviews.counts()["all"] == 23 and not seen(pg.b_add) and "to look at" in pg.say.text() and not click("accept", pg.reviews.rows()[0]["id"]))

# what cannot be added says why
pg.open_draft(did)
n0 = pg.reviews.counts()["all"]
other = docx(os.path.join(loose, "Heron.docx"), p("Invoices are due on the first ", ins(r("business "), "Ben Carter", 1), "day of each month.") + p("Late invoices are held."))
bad = os.path.join(loose, "Torn.docx"); open(bad, "wb").write(b"not a Word file")
pg.add_copies([other, bad, os.path.join(S, "C01_prose.pdf")]); app.processEvents()
check("a copy of something else, a file that does not open and one with no comments each say why", "does not look like a copy of Volume I" in pg.say.text() and "Torn.docx can" in pg.say.text() and "it is damaged or was cut short" in pg.say.text() and "no comments in it" in pg.say.text()
      and pg.reviews.counts()["all"] == n0, pg.say.text())
pg.show_copies()
check("at most five commands in the bar", len(pg.bar.visible_commands()) <= 5)
pg.bar.action("Word Files Made from PDFs").trigger(); app.processEvents()
check("the Word files made from a reviewer's PDF are under More", seen(pg.pane) and not seen(pg.page_view))
pg.pane.b_back.click(); app.processEvents()
check("... with a way back", seen(pg.page_view) and not seen(pg.pane))
w.go("home"); w.close_effort() if hasattr(w, "close_effort") else None
check("nothing went wrong unseen", not oops, oops)
print("REVIEWERS43590", "OK" if all(checks) else "FAILED", f"({sum(checks)}/{len(checks)})")
hangguard.end(0 if all(checks) else 1)
