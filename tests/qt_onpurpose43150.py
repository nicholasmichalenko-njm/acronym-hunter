"""4.315.0 (BD-E): choices made on purpose on First Use (skqt/purposebox.py), offscreen: marked on a finding or on any term, listed under On
Purpose, undone ones first to decide with Put It Back, a copy with Word comments and one without. Fictional (Kestrel) content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_MOTION"] = "0"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import acrfix as F, effort as E, onpurpose as ONP, setupcomments as SC, zipfile, office_pdf as OP, wordplace as WP, wordbox as WB, wordpages as WPG, acrmore as AM, docxw, firstusefix as FX
OP.available = lambda: False
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow
from skqt import acrwordview as WV, foundview as FV
from skqt.draftacrpage import DraftAcrPage

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1700, 1000); w.show()
w.open_effort("Kestrel")
w.go("acronyms"); app.processEvents()
ap = w.acronym_page
if ap.session is None:
    ap.load(); app.processEvents()
s = ap.session
for t, dfn in (("KPO", "Kestrel Program Office"), ("QRV", "Quick Response Vehicle"), ("KSE", "Kestrel Space Element"),
               ("KGS", "Kestrel Ground Station")):
    AM.add_manual(s, t, "Acronym", dfn, "", ("results", "list"))

def draft(name, one, two, three, more=()):
    d = docxw.Doc(); d.heading("1 Approach", 1)
    for x in (one, "The bay holds the plan.", two, "The KGS links.", three, *more):
        d.para(x)
    p = os.path.join(EDIR, name); d.save(p)
    return p


def texts(path):
    from lxml import etree
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
    W_ = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    return ["".join(t.text or "" for t in p.iter(W_ + "t") if not any(True for _ in t.iterancestors(W_ + "ins"))) for p in F._paras(root)], \
        ["".join(t.text or "" for t in p.iter(W_ + "t")) for p in F._paras(root)]


ONE, TWO, THREE = ("The KPO leads every shift of the season.", "The Kestrel Program Office (KPO) signs the plan each week. The KPO files it. The KPO keeps it.",
                   "The Quick Response Vehicle (QRV) moves first. The QRV docks. The QRV rests.")
v1 = draft("Kestrel_VolI_v1.docx", ONE, TWO, THREE)
pg = DraftAcrPage(w); pg.resize(1400, 900); pg.refresh = lambda: None; pg.show()
rv = pg.review; rv.setVisible(True); rv.page, rv.volume = ap, "Volume I"
w.draftacr_page = pg
pu = rv.purpose
names = lambda st=None: [(f["term"], f["kind"]) for f in rv.shown(st)]
sel = lambda term, kind: rv.select(next(i for i, f in enumerate(rv.rows) if (f["term"], f["kind"]) == (term, kind)))


def run():
    rv.load(v1); app.processEvents()
    chip = rv.count_btns["On Purpose"]
    check("a chip beside To decide, Accepted and Denied, at none", chip.text() == "On Purpose 0" and chip.isVisibleTo(pg), chip.text())
    check("the bar keeps five commands", len(pg.bar.commands) == 5, pg.bar.labels())
    n0 = len(rv.shown("To decide"))

    # ---- a finding answered: it is written so on purpose
    sel("KPO", "before")
    check("a finding offers On Purpose on its right-click and in its card", "On Purpose..." in [t for t, _f in rv.row_actions()]
          and "href=\"purpose\"" in rv.card.toHtml(), [t for t, _f in rv.row_actions()])
    f = rv.current()
    c = pu.mark(f, reason="The summary is read by executives", who="Dana Reed")
    app.processEvents()
    check("marked: kept with its term, its sentence and the reason", c and (c["term"], c["how"], c["reason"], c["who"]) ==
          ("KPO", "term", "The summary is read by executives", "Dana Reed"), c)
    check("... the finding is no longer to decide, and its answer is kept for Word", len(rv.shown("To decide")) == n0 - 1
          and FX.answers(rv._ws(), "Volume I").get(FX.key(f)) == FX.LEAVE, names())
    check("... and the chip counts it", chip.text() == "On Purpose 1", chip.text())

    # ---- a term with no finding
    check("Mark a Term offers the terms this draft uses", {"KPO", "QRV", "KGS"} <= set(pu.terms()), pu.terms())
    pl = pu.places("QRV")
    check("... and each place of one, the first use said", [p["how"] for p in pl] == ["both", "term", "term"] and pl[0]["first"]
          and not pl[1]["first"], pl)
    from skqt.purposebox import PlaceDialog
    d = PlaceDialog(rv, pu); d.term.setCurrentText("QRV"); app.processEvents()
    check("the window lists the term's places, the first use picked", d.at.count() == 3 and d.at.currentRow() == 0 and "first use" in d.at.item(0).text()
          and d.picked()[0] == "QRV" and d.ok.text() == "Keep on Purpose", [d.at.item(i).text() for i in range(d.at.count())])
    d.deleteLater()
    pu.mark_place("QRV", pl[0], "", "Dana Reed"); app.processEvents()
    rv.set_filter("On Purpose")
    check("On Purpose lists both as kept", names("On Purpose") == [("KPO", "kept"), ("QRV", "kept")], names("On Purpose"))
    sel("KPO", "kept"); app.processEvents()
    t = rv.card.toPlainText()
    check("the card says how it is kept, why, who and in which draft", "acronym" in t and "The summary is read by executives" in t
          and "Dana Reed" in t and "Kestrel_VolI_v1.docx" in t, t)
    check("the bar: nothing to put back; Not on Purpose Anymore", not pg.b_fix.isEnabled() and pg.b_leave.text() == "Not on Purpose Anymore"
          and pg.b_leave.isEnabled(), (pg.b_fix.text(), pg.b_leave.text()))

    # ---- used once, the acronym alone on purpose: the exported copy leaves it alone
    rv.volume = "Volume III"; rv.load(v1); rv.set_filter("To decide"); sel("KGS", "once")
    pu.mark(reason="", who="Dana Reed"); sel("KPO", "before"); rv.take(); app.processEvents()
    rv.export_copy(); _w, now = texts(rv.copy_path())
    check("a term used once and kept as the acronym is not spelled out by the export", "The KGS links." in now, now)
    rv.volume = "Volume I"; rv.load(v1); rv.set_filter("On Purpose"); app.processEvents()

    # ---- a fix accepted first, then marked on purpose: the mark wins
    rv.volume = "Volume IV"; rv.load(v1); rv.set_filter("To decide"); sel("KPO", "before"); rv.take(); rv.set_filter("Accepted")
    pu.mark(rv.rows[0], reason="", who="Dana Reed"); app.processEvents()
    check("accepted, then On Purpose: no longer among the accepted fixes", ("KPO", "before") not in names("Accepted")
          and ("KPO", "before") in names("Denied"), names("Accepted"))
    rv.set_filter("On Purpose"); sel("KPO", "kept"); rv.leave(); rv.set_filter("To decide"); sel("KPO", "before"); pu.mark(reason="", who="Dana Reed")
    rv.set_filter("On Purpose"); sel("KPO", "kept"); rv.leave(); rv.undo(); app.processEvents()
    check("let go, marked again, let go again, Undo: kept", names("On Purpose") == [("KPO", "kept")], names("On Purpose"))
    rv.volume = "Volume I"; rv.load(v1); rv.set_filter("On Purpose"); app.processEvents()

    # ---- before: the copy with comments
    out = pu.copy_with_comments()
    check("a copy with a comment on each, the draft untouched", out and os.path.basename(out) == "Kestrel_VolI_v1 (on purpose).docx"
          and len(SC.comments_of(out)) == 2 and SC.count(v1) == 0, out)
    check("... the comment says why, and to keep it", any("The summary is read by executives" in x and "Please keep it this way" in x
          for _a, x in SC.comments_of(out)), SC.comments_of(out))

    # ---- after: the next draft undid one
    v2 = draft("Kestrel_VolI_v2.docx", ONE.replace("The KPO", "The Kestrel Program Office (KPO)"), TWO, THREE)
    rv.load(v2); app.processEvents()
    check("the choice undone is first to decide", rv.filter == "To decide" and names()[0] == ("KPO", "undone"), names())
    check("... under a heading that says so", rv.group_heads()[0] == "Undone, but on purpose", rv.group_heads())
    rv.select(0); app.processEvents(); t = rv.card.toPlainText()
    check("the card: what it was, what it is now, and why", "Was: KPO" in t and "Now: Kestrel Program Office (KPO)" in t
          and "executives" in t, t)
    check("the bar: Put It Back, or Not on Purpose Anymore", pg.b_fix.text() == "Put It Back" and pg.b_fix.isEnabled()
          and not pg.b_all.isEnabled(), pg.b_fix.text())
    data = __import__("json").load(open(ONP.shared_path(w.effort_path), encoding="utf-8"))["volumes"]["Volume I"]
    check("the macros' file has the kept one, and counts the undone one", [x["term"] for x in data["choices"]] == ["QRV"]
          and data["undone"] == 1, data)
    check("the same term's other findings wait for that answer", ("KPO", "again") not in names(), names())
    rv.take(); app.processEvents()
    sel("KPO", "again")
    check("... then come back, warned: spelled out there is what the choice needs", "is being put back in paragraph 2" in rv.card.toPlainText(),
          rv.card.toPlainText())
    check("Put It Back: under Accepted", ("KPO", "undone") in names("Accepted"), names("Accepted"))
    data = __import__("json").load(open(ONP.shared_path(w.effort_path), encoding="utf-8"))["volumes"]["Volume I"]
    check("... and no longer counted", data["undone"] == 0, data["undone"])
    rv.export_copy()
    was, now = texts(rv.copy_path())
    check("the copy puts it back as a tracked change; the draft is as it was", any(x.startswith("The KPO leads") for x in now)
          and texts(v2)[1][1].startswith("The Kestrel Program Office (KPO) leads"), now[:3])
    rv.undo(); app.processEvents()
    check("Undo: to decide again", names()[0] == ("KPO", "undone"), names())
    rv.select(0); rv.leave(); app.processEvents()
    check("Not on Purpose Anymore: under Denied, and no longer kept", ("KPO", "undone") in names("Denied")
          and [c["term"] for c in ONP.choices(rv._ws(), "Volume I")] == ["QRV"], names("Denied"))
    rv.undo(); app.processEvents()
    check("... Undo keeps it again", len(ONP.choices(rv._ws(), "Volume I")) == 2 and names()[0] == ("KPO", "undone"))

    # ---- the app's own finding at the undone place waits for this answer
    v3 = draft("Kestrel_VolI_v3.docx", ONE, TWO, "The QRV moves first. The QRV docks. The QRV rests. The Quick Response Vehicle (QRV) lands.")
    rv.load(v3); app.processEvents()
    check("one place, one question: the undone choice, not the app's finding too", ("QRV", "undone") in names()
          and ("QRV", "before") not in names(), names())
    check("the choice the draft kept still answers its finding", ("KPO", "before") not in names() and ("KPO", "kept") in names("On Purpose"), names())
    sel("QRV", "undone"); rv.leave(); app.processEvents()
    check("not on purpose anymore: the app's finding is asked", ("QRV", "before") in names(), names())
    rv.undo(); sel("QRV", "undone"); rv.take(); app.processEvents()
    check("put back: the app's finding is not asked", ("QRV", "before") not in names(), names())
    rv.export_copy(); _w, now = texts(rv.copy_path())
    check("... and the words go in once", now[5].count("Quick Response Vehicle (QRV) moves") == 1 and now[5].count("(") == 2, now[5])

    # ---- a term gone from the volume
    v4 = draft("Kestrel_VolI_v4.docx", ONE, TWO, "Crews rest.")
    rv.load(v4); app.processEvents()
    check("a term gone from the volume: said under On Purpose, never to put back", ("QRV", "gone") in names("On Purpose")
          and ("QRV", "gone") not in names(), names("On Purpose"))
    rv.set_filter("On Purpose"); sel("QRV", "gone"); app.processEvents()
    check("... and the card and the line say it", "no longer in this volume" in rv.card.toPlainText() and not pg.b_fix.isEnabled(), rv.card.toPlainText())

    # ---- a draft that came back with Stationkeeper's comments
    v5 = os.path.join(EDIR, "Kestrel_VolI_v5.docx")
    __import__("shutil").copyfile(out, v5)
    rv.load(v5); rv.set_filter("On Purpose"); app.processEvents()
    check("a draft with Stationkeeper's comments still in it says so", "2 comments by Stationkeeper" in pu.line.text(), pu.line.text())
    clean = pu.copy_without_comments()
    check("a copy without them, the draft untouched", clean and SC.count(clean) == 0 and SC.count(v5) == 2, clean)

    # ---- not on this list for another volume; the tab's count leaves kept ones out
    rv.volume = "Volume II"; rv.load(v1); app.processEvents()
    check("another volume has none of them", rv.count_btns["On Purpose"].text() == "On Purpose 0" and ("KPO", "before") in names(), names())
    rv.volume = "Volume I"; rv.load(v1)
    pg.rows = [{"volume": "Volume I", "report": rv.report}]
    import skqt.acrtabcount as TC
    check("the tab's count leaves the kept choices out", TC._first_use(w) == sum(1 for f in rv.report["findings"] if f["kind"] not in ("kept", "unlisted")))
    w.close()


try:
    run()
except Exception:  # noqa: BLE001  a fault here is named, not a crash
    import traceback
    check("the checks ran to the end", False, traceback.format_exc())
print(f"QT ONPURPOSE 43150 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
