"""4.89.0 (S6): the idea tray on the Outline page. Send to idea tray (K) in Shred's passes makes a card with the piece's
customer reference and nothing opens; the Idea tray button above the outline says how many are not yet placed and
opens the pane beside it; + Idea types one; the evaluation factors and the customer headings come in one step; a card
dragged between headings becomes a heading, dropped on a heading a writing note (in the setup with its source); a
group makes one heading; Park and Back to the tray; key points from before are Theme cards (the key point itself);
pieces sent with Send to Outline are To mark cards until marked; each change is one Ctrl+Z on the Outline page; the
cards and the outline's links survive a save and a reopen. Fictional (Kestrel)."""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import compliance as C, effort as E
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme
from skqt.mainwin import MainWindow

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "cfg"); os.makedirs(cfg)
ED = os.path.join(tmp, "Kestrel"); os.makedirs(ED)
LIST = os.path.join(ED, "Kestrel_Effort_List.xlsx"); L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
w = MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()
w.read_page.read(PDFS, os.path.join(ED, "Kestrel_Compliance_Matrix.xlsx"))
t0 = time.time()
while not (w.review is not None and w.stack.currentWidget() is w.assign_page) and time.time() - t0 < 120:
    app.processEvents(); time.sleep(0.02)
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt
from PySide6.QtTest import QTest
import custstruct as CS, excerpts as EX, ideas as I, outline_ops as O, setupdoc as SD
import effortrec as RR
from skqt import ideatray as IT
pg = w.assign_page
SHOT = os.environ.get("SK_SHOT_DIR")
M = pg.R.M
rec = RR.Record(w.ws.root)


def status():
    return w.statusBar().currentMessage()


def bar():
    __import__("skqt.shredselbar", fromlist=["x"]).refresh(pg); app.processEvents()
    return pg.sel_bar


# a key point captured before 4.89.0, and a piece sent with Send to Outline
rows = [it for it in pg.R.rows_of(pg.file) if it.get("type") != "Heading"]
h1, a, b, c, d = rows[2], rows[3], rows[5], rows[6], rows[8]
kp = EX.add(rec, "keypoint", [EX.part_of(c)], note="lead with the test campaign")
CS.send(M, d)
CS.mark(M, h1, "L.3", "Proposal Content", 1)

# ---------------------------------------------------------------- Shred: Send to idea tray (K)
w.go("comppass"); app.processEvents()
pg.select(a["id"]); app.processEvents()
f = bar()
check("in a pass the bar has Send to idea tray  K, after Send to Outline", f.tray is not None and f.tray.text() == "Send to idea tray  K"
      and not f.tray.isChecked(), getattr(f.tray, "text", lambda: None)())
QTest.keyClick(pg.view, Qt.Key_K); app.processEvents()
own = I.for_piece(M, a["id"])
check("K makes a card from the piece: its first words, tagged Requirement, with the customer's reference", own is not None
      and own["tag"] == "Requirement" and own["ref"] == CS.ref_of(M, a) == "L.3" and own["title"].split()[0] in a["text"], own)
check("... nothing opens: the page stays in Shred, and the status line says so", w.stack.currentWidget() is pg and "idea tray" in status(), status())
check("... the button now reads pressed", bar().tray.isChecked())
check("... no key point was captured (K used to be Key point here)", len(EX.excerpts(rec, "keypoint")) == 1)
QTest.keyClick(pg.view, Qt.Key_K); app.processEvents()
check("a second press takes it back", I.for_piece(M, a["id"]) is None and "Taken back" in status(), status())
pg.R.undo_last(); app.processEvents()
check("Undo takes the taking back back", I.for_piece(M, a["id"]) is not None)
pg.select(b["id"]); app.processEvents(); bar().tray.click(); app.processEvents()
ib = I.for_piece(M, b["id"])
check("the button does what K does", ib is not None)
w.go("delivpass"); app.processEvents(); pg.select(rows[9]["id"]); app.processEvents()
check("Deliverables has it too", bar().tray is not None)
w.go("assign"); app.processEvents()

# ---------------------------------------------------------------- the Outline page
M.outline[:] = []
O.add(M, "Technical Approach"); O.add(M, "Management")
SD.setup_of(M)["outline_from"] = "ours"
w.go("outline"); app.processEvents()
op = w.outline_page
check("the Idea tray button sits above the outline, with how many are not yet placed", op.b_tray.isVisibleTo(op)
      and op.b_tray.text() == "Idea tray  4" and not op.tray.isVisibleTo(op), op.b_tray.text())
op.b_tray.click(); app.processEvents()
tr = op.tray
check("it opens the tray beside the outline", tr.isVisibleTo(op) and op.tray_split.sizes()[-1] > 200, op.tray_split.sizes())
texts = [tr.list.item(i).text() for i in range(tr.list.count())]
check("four cards: the two sent, the key point (Theme), the piece to mark (To mark)", len(texts) == 4
      and any("Theme · Key point" in t for t in texts) and any("To mark" in t for t in texts), texts)
check("... the line counts them", tr.state.text() == "4 not yet placed · 0 placed · 0 parked", tr.state.text())
c1 = tr.add(answer={"title": "Digital twin discriminator", "note": "Proof: the 2025 pilot", "tag": "Theme"})
check("+ Idea types one", c1 is not None and I.own(M, c1["id"])["note"] == "Proof: the 2025 pilot" and op.b_tray.text() == "Idea tray  5", op.b_tray.text())
check("an idea needs a title", tr.add(answer={"title": "  "}) is None)

# drop between headings: a heading; drop on a heading: a writing note
b_ = op.builder()
b_.fill_tree(); app.processEvents()
lab_ta = next(C.outline_label(o) for o in M.outline if o["title"] == "Technical Approach")
lab_mg = next(C.outline_label(o) for o in M.outline if o["title"] == "Management")
lab = tr.dropped([c1["id"]], lab_ta, "after")
check("a card dropped below a heading becomes a heading after it", lab and [o["title"] for o in M.outline] ==
      ["Technical Approach", "Digital twin discriminator", "Management"] and M.outline[1].get("idea") == c1["id"], [o["title"] for o in M.outline])
check("... the card reads Placed, under that heading", I.card(M, rec, c1["id"])["status"] == I.PLACED and I.placed_in(M, c1["id"]) == [lab])
w.undo_here(); app.processEvents()
check("Ctrl+Z on the Outline page takes it out again", [o["title"] for o in M.outline] == ["Technical Approach", "Management"]
      and I.card(M, rec, c1["id"])["status"] == I.NOT_PLACED, [o["title"] for o in M.outline])
lab = tr.dropped([c1["id"]], lab_mg, "before")
check("dropped above a heading: before it", [o["title"] for o in M.outline] == ["Technical Approach", "Digital twin discriminator", "Management"])
lab_dt = C.outline_label(M.outline[1])
n = tr.dropped([own["id"]], lab_ta, "into")
check("a card dropped on a heading is a writing note for that section", n == 1 and M.outline[0].get("ideas") == [own["id"]])
lines = I.setup_lines(M, M.outline[0])
check("... in the setup with its source", lines and lines[0][1] == "pm" and lines[0][0].startswith("Idea: ") and "(L.3" in lines[0][0], lines)
check("a heading made from a card says where it came from", I.setup_lines(M, M.outline[1]) == [("Inspired by: Typed", "note")]
      or I.setup_lines(M, M.outline[1])[0][0].startswith("Inspired by"), I.setup_lines(M, M.outline[1]))
n = tr.dropped(["kp:" + kp], lab_ta, "into")
rec = RR.Record(w.ws.root)
check("a key point dropped on a heading is put in that section, the key point itself", n == 1 and EX.get(rec, kp).get("sections") == [lab_ta]
      and I.card(M, rec, "kp:" + kp)["status"] == I.PLACED)
check("... it still fills the matrix's Key points column (it is the same capture)", len(EX.excerpts(rec, "keypoint")) == 1)
check("a piece to mark is not dropped as a heading: the status line says where it is marked",
      tr.dropped(["tm:" + d["id"]], lab_ta, "after") is None and "From the customer's document" in status(), status())
# the drop itself, through the tree
b_.fill_tree(); app.processEvents()
lab_mg = next(C.outline_label(o) for o in M.outline if o["title"] == "Management")
from PySide6.QtWidgets import QTreeWidgetItemIterator
it_mg, itr = None, QTreeWidgetItemIterator(b_.btree)
while itr.value():
    if itr.value().data(0, Qt.UserRole) == lab_mg:
        it_mg = itr.value()
    itr += 1
r = b_.btree.visualItemRect(it_mg)
check("on the tree: the middle of a row is onto it, its top quarter before it, its bottom after it", tr._drops is not None
      and tr._drops.target(r.center()) == (lab_mg, "into") and tr._drops.target(QPoint(r.center().x(), r.top() + 1)) == (lab_mg, "before")
      and tr._drops.target(QPoint(r.center().x(), r.bottom())) == (lab_mg, "after"), r)
# a group of cards: one heading
gb = I.add(M, "Schedule realism", tag="Requirement"); gc = I.add(M, "Risk register", tag="Theme")
tr.refresh()
lab_g = tr.heading([gb["id"], gc["id"]], lab_mg, "after", title="Schedule and risk")
o = M.outline[O.index_of(M, lab_g)]
check("Make one heading from these: the first made it, the rest are its writing notes", o["title"] == "Schedule and risk"
      and o.get("idea") == gb["id"] and o.get("ideas") == [gc["id"]] and I.card(M, rec, gc["id"])["status"] == I.PLACED)
tr.pick([gc["id"]]); m = tr.menu()
check("right-click has Make it a heading, a writing note, Edit, Back to the tray, Park and Remove",
      {"Edit...", "Back to the tray", "Park", "Remove"} <= {x.text() for x in m.actions()}, [x.text() for x in m.actions()])
tr.back([gc["id"]])
check("Back to the tray: off the heading's notes, the heading stays", I.card(M, rec, gc["id"])["status"] == I.NOT_PLACED
      and O.index_of(M, lab_g) >= 0)
tr.park([gc["id"]])
check("Park: counted apart", I.counts(M, rec)[I.PARKED] == 1 and "1 parked" in tr.state.text(), tr.state.text())
tr.edit(gc["id"], answer={"title": "Risk register, weekly", "note": "", "tag": "Graphic idea"})
check("Edit changes the title and the tag", I.own(M, gc["id"])["title"] == "Risk register, weekly" and I.own(M, gc["id"])["tag"] == "Graphic idea")
# cards in one step
rec.data.setdefault("eval_factors", []).extend([{"id": "f1", "name": "Technical", "order": 1}, {"id": "f2", "name": "Approach", "parent": "f1", "order": 1}]); rec.save()
nf = tr.add_factors()
check("Add the evaluation factors: a card for each, once", nf == 2 and tr.add_factors() == 0)
nh = tr.add_heads()
check("Add the customer headings: a card for each marked in Shred, once", nh == 1 and tr.add_heads() == 0
      and any(c.get("title") == "Proposal Content" for c in I.store(M)))
# To mark: marking takes it away
check("To mark: double-click opens the marking on the piece", tr.open_card("tm:" + d["id"]) == "mark" and w.stack.currentWidget() is pg)
import structmark as SMK
SMK.marks(M)[d["id"]] = {"level": "h1"}
w.go("outline"); app.processEvents()
check("once marked it leaves the tray", I.card(M, rec, "tm:" + d["id"]) is None)
# the setup and the packet
import kickoff as K
pk = K.section_pack(rec, M, lab_ta)
check("the kickoff packet carries the section's writing notes", pk["ideas"] and pk["ideas"][0]["where"].startswith("L.3"), pk.get("ideas"))
out = os.path.join(tmp, "setup"); os.makedirs(out)
try:
    SD.export(M, out, bins=SD.review_bins(w.ws.root))
    import glob
    txt = " ".join(" ".join(x[0] for x in SD.docx_paragraphs(p)) for p in glob.glob(os.path.join(out, "*.docx")))
    check("the setup prints the writing note and where a heading came from", "Idea: " in txt and "Inspired by" in txt, txt[:300])
except Exception as ex:  # noqa: BLE001
    check("the setup exports", False, repr(ex))
if SHOT:
    op.b_tray.setChecked(True); op.refresh_tray_button(); w.resize(1500, 950); app.processEvents()
    tr.refresh(); app.processEvents()
    w.grab().save(os.path.join(SHOT, "s6_outline_tray.png"))
    w.go("comppass"); app.processEvents(); pg.select(b["id"]); app.processEvents()
    w.grab().save(os.path.join(SHOT, "s6_shred_bar.png"))
    w.go("outline"); app.processEvents()
w.close()
print(f"QT IDEATRAY 4890 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
