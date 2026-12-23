"""4.311.0 (WP-C of claude/stationkeeper-acronyms-direction.md, "PDFs scroll too, and First Use"; his card 2026-12-22
17:46 MT, "Draft's own pages beside the findings"), offscreen, on a fictional effort.

First Use shows the draft's own pages (the page copy Word makes) beside the findings, every page in one scrolling view.
The finding picked is ringed at its place, and the other places its fix touches; every other finding is boxed in its
state's color. The next finding glides into view only when it is off screen. A click on a box picks that finding. The
findings and the answers are the same as without the pages. No copy yet: a line says so, and the pages come when Word
has made them; no Word: as before, with one line saying why. Word is stood in for by a PDF written here from the
file's own paragraphs. Fictional (Kestrel) content only."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
os.environ["SK_MOTION"] = "1"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, office_pdf as OP, wordplace as WP, wordbox as WB, wordpages as WPG, acrmore as AM, docxw, firstusefix as FX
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


def pdf(path, pages):
    """Pages of lines (Helvetica 11), as Word's page copy would hold them."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines in pages:
        esc = [l.replace("\\", " ").replace("(", "\\(").replace(")", "\\)") for l in lines]
        body = "BT /F1 11 Tf 72 740 Td 14 TL " + " ".join(f"({l}) Tj T*" for l in esc) + " ET"
        objs.append(f"<< /Length {len(body)} >>\nstream\n{body}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objs)} 0 R /Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(len(objs))
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out)); out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    with open(path, "wb") as f:
        f.write(out)


def wrap(text, most=88):
    out, line = [], ""
    for x in text.split():
        if line and len(line) + 1 + len(x) > most:
            out.append(line); line = x
        else:
            line = f"{line} {x}".strip()
    return out + ([line] if line else [])


made, broken = [], []


def word(paths, folder, **_k):
    """Stands in for Word: the file's paragraphs on pages, a new page at each heading."""
    out = {}
    for p in paths:
        made.append(p)
        if broken:
            out[p] = RuntimeError(broken[0]); continue
        pages = [[]]
        for q in WP.paragraphs(p):
            if q["heading"] and pages[-1]:
                pages.append([])
            pages[-1] += wrap(q["text"]) + [""]
        os.makedirs(folder, exist_ok=True)
        c = OP.copy_path(p, folder)
        pdf(c, pages)
        out[p] = c
    return out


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
FILL = "The bay holds the plan and the crew follows it on every shift of the week, in every season."


def draft(path, more=()):
    d = docxw.Doc()
    d.heading("1 Approach", 1)
    d.para("The KPO leads. The QRV moves first. The KSE flies.")
    for _ in range(4):
        d.para(FILL)
    d.table(["Item", "Owner"], [["Pump", "KPO"]], [4000, 4000])  # a table: its cells are paragraphs too, never a first use
    d.heading("2 Vehicles", 1)
    d.para("The KPO reviews. The Quick Response Vehicle (QRV) carries the crew. The QRV docks.")
    for _ in range(14):
        d.para(FILL)
    d.heading("3 Space", 1)
    d.para("The Kestrel Space Element (KSE) holds the payload. The KPO signs. The KSE turns.")
    d.heading("4 Ground", 1)
    d.para("The Kestrel Ground Station (KGS) links. The KGS hands over. The KGS reports. The Kestrel Ground Station (KGS) logs.")
    for x in more:
        d.para(x)
    d.save(path)


v1 = os.path.join(EDIR, "Kestrel_VolI_draft_v1.docx"); draft(v1)
pg = DraftAcrPage(w); pg.resize(1400, 900)
pg.refresh = lambda: None                             # this check loads its own draft
pg.show()
rv = pg.review
rv.setVisible(True)
rv.page, rv.volume = ap, "Volume I"
PG = rv.pages
v = PG.view


def pump(n=20):
    for _ in range(n):
        app.processEvents(); time.sleep(0.01)


def settle(secs=15):
    t = time.time()
    while time.time() - t < secs:
        pump(5)
        if not [x for x in FV._ALIVE if x.isRunning()] and (v.glide is None or v.glide.state() != v.glide.State.Running):
            break
    pump(8)


def summary():
    return [(f["term"], f["kind"], f["para"]) for f in rv.report["findings"]]


def pick(term, kind=None):
    rv.select(next(i for i, f in enumerate(rv.rows) if f["term"] == term and kind in (None, f["kind"]))); settle()
    return rv.current()


def under(b, page):
    return " ".join(t for bx, t in WB.page_words(v.pdf, page) for q in [v.to_scene(page, bx)]
                    if q[0] < b[2] and b[0] < q[2] and q[1] < b[3] and b[1] < q[3])


def run():
    # ---- no Word on this PC: as before, and why
    rv.load(v1); settle()
    before = summary()
    check("no Word: no pages, the findings and the fix as before", not v.isVisible() and rv.list.isVisible() and rv.card.isVisible()
          and rv.rows)
    check("... and one line says why", "Word is not on this PC" in PG.line.text() and PG.line.isVisible(), PG.line.text())

    # ---- Word makes the copy in the background
    OP.available = lambda: True
    OP.make_many = word
    WV.TEST_WORD = True
    rv.path = None; rv.load(v1)
    check("Word is making the pages: a line says so, the findings can be answered meanwhile", "Word is making" in PG.line.text()
          and rv.rows and not v.isVisible(), PG.line.text())
    settle()
    check("made once; the draft's own pages show beside the findings", made == [v1] and v.isVisible() and rv.card.isVisible()
          and rv.list.isVisible() and v.width() > 350, (made, v.isVisible(), v.width()))
    check("every page in one view", len(v.sizes) == 4 and v.tops == sorted(set(v.tops)), v.tops)
    check("the same findings as without the pages", summary() == before, (summary(), before))

    # ---- each finding at its own words
    bad = []
    for f in rv.report["findings"]:
        if f["kind"] == "unlisted":
            continue
        got = PG.places.get(id(f)) or []
        if not got or not any(f["term"] in under(v.to_scene(p["page"], b), p["page"]) for p in got for b in p["boxes"][-1:]):
            bad.append((f["term"], f["kind"], got))
    check("each finding is boxed on its own words", not bad, bad)
    f = pick("QRV")
    pl = PG.places[id(f)]
    check("a term used before it is spelled out: its first use on page 1, and where it is spelled out on page 2",
          [(p["page"], p["main"]) for p in pl] == [(0, True), (1, False)], pl)
    check("... the first use is ringed, and the other place", len(PG.rings) >= 2)
    check("the line says the page", PG.line.text() == "QRV is on page 1 of 4; its fix also changes page 2.", PG.line.text())

    # ---- the next finding: a glide only when it is off screen
    sb, moves = v.verticalScrollBar(), []
    hook = sb.valueChanged.connect(lambda y: moves.append(y))
    pick("KSE")
    check("the next finding in view: the page does not move", moves == [], moves[:4])
    f = pick("KGS")
    b = v.to_scene(PG.places[id(f)][0]["page"], PG.places[id(f)][0]["boxes"][0])
    check("off screen: the view glides to it, in small steps", len(set(moves)) > 3
          and v.shown().contains(QRectF(b[0], b[1], b[2] - b[0], b[3] - b[1])), len(set(moves)))
    check("... and the line follows", PG.line.text() == "KGS is on page 4 of 4.", PG.line.text())
    sb.valueChanged.disconnect(hook)

    # ---- a click on a box, and the answers' colors
    k = next(f for f in rv.rows if f["term"] == "KPO")
    b = v.to_scene(0, PG.places[id(k)][0]["boxes"][0])
    v.on_click(QPointF((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); settle()
    check("a click on a box picks its finding", rv.current() is k, rv.current() and rv.current()["term"])
    c0 = PG.color(k)
    rv.take(); settle()
    check("Accept: the box turns to the accepted color, and the next finding is picked", PG.color(k) != c0
          and rv.current() is not None and rv.current() is not k, PG.color(k))
    v.on_click(QPointF((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); settle()
    check("a click on an accepted box shows it under Accepted", rv.filter == "Accepted" and rv.current() is k, rv.filter)
    rv.undo(); rv.set_filter("To decide"); settle()
    check("Undo: to decide again, on the page too", PG.color(k) == c0 and FX.answers(rv._ws(), rv.vol()).get(FX.key(k)) in (None, ""))
    n0 = rv.current()
    v.on_click(QPointF(5, 5)); settle()
    check("a click on empty paper changes nothing", rv.current() is n0)

    # ---- another draft, and a draft changed on disk while Word was at work
    v2 = os.path.join(EDIR, "Kestrel_VolII_draft_v1.docx"); draft(v2, ["The QRV returns."])
    rv.volume = "Volume II"; rv.load(v2); settle()
    check("another draft: its own pages", v.isVisible() and v.pdf == WPG.copy_of(v2, WV._folder(ap.onpage)), v.pdf)
    real = OP.make_many

    def slow(paths, folder, **kw):
        time.sleep(0.1); draft(paths[0], ["The KSE lands.", "The KSE rests."])
        return real(paths, folder, **kw)
    v3 = os.path.join(EDIR, "Kestrel_VolIII_draft_v1.docx"); draft(v3, ["The KPO closes."])
    OP.make_many = slow
    rv.volume = "Volume III"; rv.load(v3); settle(); OP.make_many = real; settle()
    check("the draft saved again meanwhile: no boxes from its old text, and a line offers to read it again", not v.isVisible()
          and "saved again" in PG.line.text() and "Read it again" in PG.line.text(), PG.line.text())
    PG.line.linkActivated.emit("again"); settle()
    check("... read again: the new text's findings on the new pages", v.isVisible() and rv.report["use"].get("KSE") == 5
          and all(id(f) in PG.places for f in rv.rows), (v.isVisible(), rv.report["use"].get("KSE")))

    # ---- Word cannot make them
    broken.append("the file is locked")
    v4 = os.path.join(EDIR, "Kestrel_VolIV_draft_v1.docx"); draft(v4, ["The KGS ends."])
    rv.volume = "Volume IV"; rv.load(v4); settle()
    check("Word cannot make the pages: the findings as before, and why", not v.isVisible() and rv.rows
          and "the file is locked" in PG.line.text(), PG.line.text())
    broken.clear()

    # ---- a finding in a picture has no place on the pages
    rv.volume = "Volume I"; rv.load(v1); settle()
    PG.select({"term": "KTX", "kind": "once", "figure": "Figure 2", "first": (10 ** 6, 0, 0), "spelled": [], "para": 0})
    check("a finding in a picture: the line says it is not marked", "not marked" in PG.line.text(), PG.line.text())
    w.close(); pump()
    check("closing leaves nothing running", not [x for x in FV._ALIVE if x.isRunning()])


try:
    run()
except Exception:  # noqa: BLE001  a fault here is named, not a crash
    import traceback
    check("the checks ran to the end", False, traceback.format_exc())
print(f"QT FIRSTUSEPAGES 43110 {'OK' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard
hangguard.end(0 if all(checks) else 1)
