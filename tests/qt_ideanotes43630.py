"""4.363.0 (LU-4) offscreen: the idea tray is gone and an idea is a note. An effort with ideas not yet placed, parked and
placed opens with the first two as notes, once; the placed one still prints in the Setup and the packet; a note's Send To
> New Heading makes a heading after the one named, and Undo takes both back; Shred makes a note from a piece. Kestrel."""
import glob, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import compliance as C, effort as E
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox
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
import custstruct as CS, effortrec as RR, kickoff as K, noteslist as NB, notesend as NS, notetopics as NT, outline_ops as O, sendto as ST, setupdoc as SD
from skqt import quicknote as QNV

rec = lambda: RR.Record(w.ws.root)
M = w.review.M
rows = [it for it in M.items if it.get("type") != "Heading" and it.get("section")]
a, b = rows[2], rows[4]
M.outline[:] = []
O.add(M, "Technical Approach"); O.add(M, "Management")
labs = O.labels(M)
S = SD.setup_of(M)
S["outline_from"] = "ours"; S["ideas_n"] = 4
S["ideas"] = [{"id": "i1", "title": "Lead with the pilot", "note": "Proof: the pilot run", "tag": "Theme", "on": "2026-12-01"},
              {"id": "i2", "title": "The Offeror shall ...", "note": "", "tag": "Requirement", "on": "2026-12-01", "src": a["id"], "ref": "L.3", "file": a["file"], "page": "2"},
              {"id": "i3", "title": "Weekly risk chart", "note": "", "tag": "Graphic idea", "on": "2026-12-01", "parked": True},
              {"id": "i4", "title": "Digital twin", "note": "Our discriminator", "tag": "Theme", "on": "2026-12-01"}]
M.outline[0]["ideas"] = ["i4"]
M.pending = True; w.save_now()


def reopen():
    w.set_matrix(C.Matrix(M.path, "Kestrel").load()); app.processEvents()
    return w.review.M


M = reopen()
got = {n["name"]: n for n in rec().data["notes"]}
check("the ideas not on the outline are notes", set(got) == {"Lead with the pilot", "The Offeror shall ...", "Weekly risk chart"}, list(got))
names = {k: t["name"] for k, t in NT.book(rec(), cfg).items()}
check("... with their words, and the tag as a topic", "Proof: the pilot run" in got["Lead with the pilot"]["text"]
      and [names[t] for t in got["Lead with the pilot"]["topics"]] == ["Theme"] and [names[t] for t in got["Weekly risk chart"]["topics"]] == ["Graphic idea"])
n2 = got["The Offeror shall ..."]
check("... one from a customer's piece has all its words and where they came from", a["text"].strip() in n2["text"] and "L.3, p. 2" in n2["text"]
      and n2["on_id"] == a["id"], n2)
check("... not yet placed waits under To Sort; parked is a kept note", got["Lead with the pilot"].get("sort") and n2.get("sort") and not got["Weekly risk chart"].get("sort"))
check("... nothing is taken out of the matrix, and the placed one stays on its heading", [c["id"] for c in SD.setup_of(M)["ideas"]] == ["i1", "i2", "i3", "i4"]
      and M.outline[0]["ideas"] == ["i4"])
NB.delete(rec(), got["Weekly risk chart"]["id"])
M = reopen()
check("opened again: none comes twice, not even one deleted since", len(rec().data["notes"]) == 2, len(rec().data["notes"]))
out = os.path.join(tmp, "setup"); os.makedirs(out)
SD.export(M, out, bins=SD.review_bins(w.ws.root))
txt = lambda: " ".join(" ".join(x[0] for x in SD.docx_paragraphs(p)) for p in glob.glob(os.path.join(out, "*.docx")))
check("a placed idea still prints in the Setup", "Idea: Digital twin. Our discriminator" in txt(), txt()[:300])
check("... and in the author's packet", K.section_pack(rec(), M, labs[0])["ideas"][0]["text"] == "Digital twin")

# ---------------------------------------------------------------- the pages
w.go("outline"); app.processEvents()
check("Outline has no idea tray", not hasattr(w.outline_page, "b_tray") and w.outline_page.holder.isVisibleTo(w) and w.outline_page.builder().isVisibleTo(w))
w.go("notes"); app.processEvents()
np = w.notes_page
np.open_note(n2["id"]); app.processEvents()
check("the note says where the customer's words came from", "From L.3, p. 2" in np.by_line.text(), np.by_line.text())
m = QMenu(); QNV.send_menu(m, w, lambda *_a: None)
check("Send To has New Heading...", "New Heading..." in [x.text() for x in m.actions()], [x.text() for x in m.actions()])

# ---------------------------------------------------------------- New Heading, and its Undo
pilot = got["Lead with the pilot"]["id"]
r0 = rec(); NS.send(r0, pilot, "section:" + labs[1])
rec_n = NB.get(rec(), n2["id"])
np.open_note(n2["id"])
before, steps = [dict(o) for o in M.outline], len(w.review.undo)
check("New Heading makes a heading after the one named", np.send("heading", answer={"title": "Thermal Control", "after": labs[0]}) == n2["id"]
      and [o["title"] for o in M.outline] == ["Technical Approach", "Thermal Control", "Management"], [o["title"] for o in M.outline])
now = O.labels(M)
check("... the note says so and no longer waits", [NS.words(rec(), e) for e in NS.of_note(rec(), n2["id"])] == [now[1]] and not NB.get(rec(), n2["id"]).get("sort"))
check("... it says so on the page, with no Send Again", len(np.sent_rows) == 1 and now[1] in np.sent_rows[0].words.text() and np.sent_rows[0].again.isHidden(),
      [x.words.text() for x in np.sent_rows])
check("... a note sent to a section renumbered by it follows", ST.went(rec(), "note", pilot)[0]["place"]["id"] == now[2])
SD.export(M, out, bins=SD.review_bins(w.ws.root))
check("... the Setup says where the heading came from", "Inspired by: L.3, p. 2" in txt())
check("... one Undo step", len(w.review.undo) == steps + 1)
w.go("outline"); app.processEvents(); w.undo_here(); app.processEvents(); w.go("notes"); app.processEvents()
M = w.review.M
check("Undo takes the heading out", [o["title"] for o in M.outline] == [o["title"] for o in before] and O.labels(M) == labs)
check("... and the note waits again, sent nowhere", NS.of_note(rec(), n2["id"]) == [] and NB.get(rec(), n2["id"]).get("sort"))
check("... and what was sent to a section is back at its old number", ST.went(rec(), "note", pilot)[0]["place"]["id"] == labs[1], ST.went(rec(), "note", pilot))
np.open_note(n2["id"]); np.send("heading", answer={"title": "Thermal Control", "after": ""}); app.processEvents()
check("with no heading named it goes at the end", M.outline[-1]["title"] == "Thermal Control")
np.take_back(NS.of_note(rec(), n2["id"])[0]); app.processEvents()
check("Take Back: the note no longer lists it, the heading stays", not NS.of_note(rec(), n2["id"]) and M.outline[-1]["title"] == "Thermal Control")
O.delete(M, O.labels(M)[-1]) if hasattr(O, "delete") else M.outline.pop()
w.save_now(); k = len(rec().data["notes"]); M = reopen()
check("a heading made from a note and taken out does not make the note twice", len(rec().data["notes"]) == k)

# ---------------------------------------------------------------- Shred
w.go("assign"); app.processEvents()
pg = w.assign_page
pg.open_file(b["file"]); pg.select(b["id"]); app.processEvents()
acts = {x.text(): x for x in pg.sentence_menu(b["id"]).actions()}
check("Shred's right-click has Make a Note", "Make a Note" in acts, list(acts))
acts["Make a Note"].trigger(); app.processEvents()
n = NB.waiting(rec())[0]
check("... with the customer's words and where they came from, under To Sort", n["on_id"] == b["id"] and b["text"].strip() in n["text"] and CS.ref_of(M, b) in n["text"]
      and b["file"] in n["text"], n)
import keys as KEYS
check("... and a key can be set for it; none is by default", "shred_note" in KEYS.KEYS and not KEYS.key("shred_note"))
w.close()
print(f"QT IDEANOTES 43630 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.exit(0 if all(checks) else 1)
