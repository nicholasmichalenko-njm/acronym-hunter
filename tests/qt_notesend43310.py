"""4.331.0 (NT-2, open item 259) offscreen: a note, or the words highlighted in it, is sent from Add a Note or the Notes tab to the
Wall of Truth (its own form, filled in), the Submission Checklist, a section, Customer Q&A, Tasks, our own questions or a
deliverable; the note lists each with Take Back and, once it changed, Send Again; each place opens the note; a role is
offered only the places it opens. Fictional (Kestrel)."""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
os.environ.update(QT_QPA_PLATFORM="offscreen", AH_TEST="1", SK_SANDBOX_TEMP="temp_qt")
tmp = tempfile.mkdtemp()
os.environ["SK_DATA_DIR"] = os.path.join(tmp, "Stationkeeper Data")
import app_gui as A
import compliance as C, custqa as CQ, effort as E, effortrec as R, noteslist as NB, notesend as NS, roleaccess as RA, walloftruth as WT, workspace as W
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
asked = []
QMessageBox.question = staticmethod(lambda *a, **k: (asked.append(a[2] if len(a) > 2 else ""), QMessageBox.Yes)[1])
from skqt import design as D, mainwin as MW, modes, quicknote as QNV

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, "" if ok else info)


app = QApplication([]); D.apply(app)
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
eff = os.path.join(tmp, "Kestrel"); os.makedirs(eff)
path = os.path.join(eff, "Kestrel_Effort_List.xlsx"); L = E.EffortList(path, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=path)
W.Workspace(W.data_dir_for(path), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
modes.save(hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1440, 900); w.show(); app.processEvents()
w.open_effort("Kestrel"); app.processEvents()


def pump(n=6):
    for _ in range(n):
        app.processEvents()


def wait(cond, secs=120):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


def shot(name):
    if os.environ.get("SHOT_DIR"):
        pump(); w.grab().save(os.path.join(os.environ["SHOT_DIR"], name + ".png"))


w.read_page.read([os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", "Section_L_print.pdf")], os.path.join(eff, "Kestrel_Compliance_Matrix.xlsx"))
check("the matrix is made", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
M = w.review.M; sec, sec2 = [C.outline_label(o) for o in M.outline][1:3]
rec = lambda: R.Record(w.ws.root)

# ---- the box
w.go("notes"); pump()
keys = [k for k, _w in QNV.places(w)]
check("the places a note can go", [k for k in ("truth", "checklist", "section:" + sec, "custqa", "task", "question") if k not in keys] == [], keys)
d = QNV.open_note(w, run=False)
d.box.setPlainText("Badges take ten days. The hangar holds 142 cleared staff."); d.name.setText("Site visit call")
check("nothing about the author until a section is picked", not d.send_to.author.isVisibleTo(d))
d.send_to.add("section:" + sec, "Section: " + sec); d.send_to.add("section:" + sec2, "Section: " + sec2); pump()
check("several places, two sections among them, and it says the author will see this", d.send_to.targets() == ["section:" + sec, "section:" + sec2]
      and d.send_to.author.isVisibleTo(d) and d.send_to.author.text().startswith("The author will see this"), d.send_to.targets())
nid = d.keep(); pump()
check("saved and sent", nid and sorted(NS.by_section(rec())) == sorted([sec, sec2]) and not NB.get(rec(), nid).get("sort"))

# ---- the Notes tab: the highlighted words
p = w.notes_page
p.open_note(nid); pump()
rows = lambda: [(r.words.text(), r.changed.isVisibleTo(p), r.again.isVisibleTo(p)) for r in p.sent_rows]
check("the note lists where it went", len(p.sent_rows) == 2 and sec in p.sent_rows[0].words.text() and "Not Sent" not in p.item_of(nid).text(4) and not any(c for _w, c, _a in rows()), rows())


def highlight(words):
    c = p.text.textCursor(); at = p.text.toPlainText().index(words)
    c.setPosition(at); c.setPosition(at + len(words), QTextCursor.KeepAnchor); p.text.setTextCursor(c); pump()


check("with nothing highlighted, all of it goes", p.send_btn.text() == "Send To")
highlight("Badges take ten days.")
check("with words highlighted, the button says so", p.send_btn.text() == "Send Highlighted To", p.send_btn.text())
p.send("checklist"); pump()
check("only those words are sent", [x["text"] for x in NS.checklist(rec())] == ["Badges take ten days."])
highlight("142 cleared staff")
tid = p.send("truth", answer={"label": "Cleared staff", "value": "142"}); pump()
t = WT.items(rec())[0]
check("a fact goes through the wall's own form: what it is and how to write it are the person's", tid and (t["label"], t["value"]) == ("Cleared staff", "142") and t["source"].startswith("From Site visit call, added by"), t)
was = w.truth_page.truth_dialog; w.truth_page.truth_dialog = lambda *a, **k: None
check("... and cancelled, nothing is sent", p.send("truth") is None and len(WT.items(rec())) == 1); w.truth_page.truth_dialog = was
p.text.setTextCursor(QTextCursor(p.text.document())); p.send("custqa"); p.send("task"); pump()
check("Customer Q&A and Tasks", len(CQ.items(rec())) == 1 and len(rec().data["tasks"]) == 1 and len(p.sent_rows) == 6, rows())
check("the first places are in full view", p.sent_area.height() >= 3 * p.sent_rows[0].sizeHint().height(), (p.sent_area.height(), p.sent_rows[0].sizeHint().height()))

# ---- changed, sent again, taken back
p.text.setPlainText("Badges take twelve days. The hangar holds 142 cleared staff."); p.keep_changes(); p.show_note(); pump()
flag = {r.entry["place"]["kind"]: r.changed.isVisibleTo(p) for r in p.sent_rows}
check("what no longer matches says Changed Since Sent and offers Send Again", flag == {"section": True, "checklist": True, "truth": False, "custqa": True, "task": True}
      and p.sent_rows[0].changed.text() == "Changed Since Sent" and p.sent_rows[0].again.isVisibleTo(p), rows())
shot("notes_sent")
row = lambda kind: next(r for r in p.sent_rows if r.entry["place"]["kind"] == kind)
highlight("cleared staff"); row("section").again.click(); pump()          # it was sent whole: the highlight does not count
check("Send Again: that section has the new words", sorted(x["text"][:18] for xs in NS.by_section(rec()).values() for x in xs) == ["Badges take ten da", "Badges take twelve"])
row("checklist").again.click(); pump()
check("a part asks for the new words to be highlighted first", [x["text"] for x in NS.checklist(rec())] == ["Badges take ten days."] and "Highlight" in p.sent_says.text() and p.sent_says.isVisibleTo(p))
highlight("Badges take twelve days."); row("checklist").again.click(); pump()
check("... then sends them", [x["text"] for x in NS.checklist(rec())] == ["Badges take twelve days."])
row("task").back.click(); pump()
check("Take Back: the task goes, the note stays", not rec().data["tasks"] and NB.get(rec(), nid) and "task" not in [r.entry["place"]["kind"] for r in p.sent_rows])
CQ.update(rec(), CQ.items(rec())[0]["id"], status="Submitted"); row("custqa").back.click(); pump()
check("one somebody has worked on since stays there, and it says so", len(CQ.items(rec())) == 1 and "stays" in p.sent_says.text(), p.sent_says.text())

# ---- each place opens the note
w.go("requirements"); pump()
rq = w.requirements_page; e = NS.checklist(rec())[0]
check("Submission Checklist lists the line as from a note", rq.select("n:" + e["id"]) and rq.tree.currentItem().text(2) == "From a Note" and "Site visit call" in rq.tree.currentItem().text(3), [rq.tree.currentItem().text(i) for i in range(5)])
pump(); words = " ".join(x.text() for x in rq.card.findChildren(D.QLabel))
check("... and its card says it is not from the solicitation", "not the solicitation" in words, words)
shot("checklist")
next(b for b in rq.card.findChildren(QPushButton) if b.text() == "Open the Note").click(); pump()
check("Open the Note goes to it", w.stack.currentWidget() is p and p.now == nid)
w.go("setups"); pump(); sp = w.setups_page.panel; sp.show_section(sec); pump()
i = next(i for i in range(sp.ctx.count()) if "Site visit call" in sp.ctx.item(i).text()); sp.ctx.setCurrentRow(i)
acts = [a.text() for a in sp.ctx_menu(run=False).actions()]
check("Setup: the section's panel lists it with its source; its menu opens the note, and does not send it to the author twice", acts[0] == "Open the Note" and "Send to authors" not in acts, acts)
shot("setup")
sp.ctx.itemDoubleClicked.emit(sp.ctx.item(i)); pump(); check("... and a double-click does", w.stack.currentWidget() is p)
w.go("outline"); pump(); b = w.outline_page.builder()
b.select(sec); pump()
check("Outline: Everything for this section has it, the source a link to the note", "Notes for this section" in b.ev_text.text() and f"href=\"{nid}\"" in b.ev_text.text().replace("'", '"'), b.ev_text.text()[-600:])
shot("outline")
b.ev_text.linkActivated.emit(nid); pump(); check("... that opens it", w.stack.currentWidget() is p)
w.go("matrix"); w.matrix_page.preview(); pump(); mp = w.matrix_page
hit = [(r, c) for r in range(mp.model.rowCount()) for c in range(mp.model.columnCount()) if "From Site visit call, added by" in mp.model.item(r, c).text()]
check("Matrix: a line in the section's row, and its tip says how to open it", len(hit) == 2 and "Double-click" in mp.model.item(*hit[0]).toolTip(), hit)
shot("matrix")
mp.table.doubleClicked.emit(mp.model.index(*hit[0])); pump(); check("... a double-click opens the note", w.stack.currentWidget() is p)

# ---- a deleted note
p.open_note(nid); asked.clear(); p.delete(); pump()
check("deleting a sent note asks, naming what stays", asked and "stays" in asked[0] and "Submission Checklist" in asked[0], asked)
check("... what was sent is still there, with the note's name and no way to open it", NS.checklist(rec()) and "Site visit call" in NS.checklist(rec())[0]["line"] and not NS.checklist(rec())[0]["nid"])
w.go("requirements"); rq.select("n:" + NS.checklist(rec())[0]["id"]); pump()
check("... its card offers to take the line out", not [b for b in rq.card.findChildren(QPushButton) if b.text() == "Open the Note"] and [b.click() for b in rq.card.findChildren(QPushButton) if b.text() == "Take Back"] and not NS.checklist(rec()))

# ---- roles
old = RA.allowed
RA.allowed = lambda prof, page, *a: False if page in ("truth", "custqa", "outline", "setups", "assign") else old(prof, page, *a)
left = {k.partition(":")[0] for k, _w in QNV.places(w)}
check("a role is offered only the places it opens", left == {"checklist", "task", "question"}, left)
m = QNV.send_menu(__import__("PySide6.QtWidgets", fromlist=["x"]).QMenu(w), w, lambda *a: None)
check("... in the menu too", "Wall of Truth" not in [a.text() for a in m.actions()])
RA.allowed = old
print(f"NOTESEND 43310 {'PASS' if all(checks) else 'FAIL'} ({sum(checks)}/{len(checks)})")
sys.stdout.flush()
import hangguard; hangguard.end(0 if all(checks) else 1)
