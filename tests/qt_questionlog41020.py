"""4.102.0, the question log, and asking for a returned storyboard again (step A4 of the setup-to-the-author-packet
direction; UX decision 97; open item 63 k), offscreen, on an effort read from the fictional RFP. Every task in an
author packet is followed by the box "A question for the proposal manager" and Your assignment has one for anything
general; a returned file's questions are read into the Question log, the second tab of Authors; a packet can come back
with only a question; reading a file twice changes nothing; a packet this effort did not send is left. An answer rides
out once at the top of the asking author's next packet and the question is then Applied; one tick sends it to every
author; an answer changed later goes out again. Ask for it again sets a storyboard that is back to Drafting, so it is
owed and the next packet says why. Fictional content only."""
import datetime, os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SHRED_CLASSIC"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, setupdoc as SD, datacalls as DC, pagebudget as PB, effortrec as RR
import authorpacket as AP, authorback as AB, authorq as AQ, authorsout as AO, storyboard as SB, branding as BR, walloftruth as WT, docxw
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, modes
from skqt import mainwin as MW
from skqt import questionlog as QL

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def days(n):
    return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()


def text_of(path):
    return zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")



import copy, docx
# ---------------------------------------------------------------- the logic alone
check("a question's words compare the same however they are spaced", AQ.norm("  Which   baseline?\n\n the 2024 one ") == "Which baseline?\nthe 2024 one"
      and AQ.norm("") == "")
# ---------------------------------------------------------------- the page
cfg = os.path.join(tmp, "config"); os.makedirs(cfg)
EDIR = os.path.join(tmp, "Kestrel"); os.makedirs(EDIR)
LIST = os.path.join(EDIR, "Kestrel_Effort_List.xlsx")
L = E.EffortList(LIST, "Kestrel"); L.pending = True; L.save()
E.Registry(os.path.join(cfg, "efforts.json")).put("Kestrel", path=LIST)
W.Workspace(W.data_dir_for(LIST), "Kestrel").set("outline_text", "Volume I Technical\n1.1 Technical Approach\n1.2 Risk")
PDFS = [os.path.join(A.BASE_DIR, "test_samples", "rfp_walk", n) for n in ("Section_L_print.pdf", "SOW.pdf")]
app = QApplication([]); theme.apply(app)
modes.save(show_set_aside=False, hide_other_roles=False)
w = MW.MainWindow(app, cfg, A.APP_VERSION); w.resize(1500, 950); w.show(); app.processEvents()


def wait(cond, secs=60):
    t = time.time()
    while not cond() and time.time() - t < secs:
        app.processEvents(); time.sleep(0.02)
    return cond()


w.open_effort("Kestrel")
w.read_page.read(PDFS, os.path.join(EDIR, "Kestrel_Compliance_Matrix.xlsx"))
check("Kestrel has its matrix", wait(lambda: w.review is not None and w.stack.currentWidget() is w.assign_page))
M, R = w.review.M, w.review
TA, RISK = "1.1 Technical Approach", "1.2 Risk"
a = next(it for it in M.items if it["text"].startswith("The Offeror shall describe its technical approach"))
R.req([a], TA); SD.set_lm(M, [a], "L")
SD.set_people(M, TA, "Dana Ruiz", "Lee Okafor"); SD.set_people(M, RISK, "Lee Okafor")
PB.set_pages(M, TA, 6)
SD.setup_of(M).setdefault("due", {})[TA] = days(4)
rec = RR.Record(w.ws.root)
WT.add(rec, "Buses delivered", "12")
BR.set_identity(rec, sensitivity="CUI")
SB.save(rec, RISK, message="Risk is retired before it costs schedule")
pg = w.authors_page
w.go("authors"); app.processEvents()

c1 = pg.add({"question": "Past performance on Osprey", "section": TA, "owner": "Dana Ruiz", "due": days(5)})
c2 = pg.add({"question": "How many risks are open?", "owner": "Sam Whitlow", "due": days(5)})
pg.table.clearSelection(); app.processEvents()
# 4.117.0 (M3): the page is a tab of the Overview, and Authors | Questions is a switch (rewritten at Nicholas's card answer of 2026-12-05).
check("the page has a switch, Authors and Questions, and opens on Authors", pg.tabs.count() == 2 and pg.sw[0].text() == "Authors"
      and pg.sw[1].text().startswith("Questions") and pg.tabs.currentIndex() == 0 and pg.sw[0].isChecked() and pg.sw_row.isVisibleTo(w)
      and not pg.tabs.tabBar().isVisibleTo(w) and "authors" in w._tab_keys and "custqa" in w._tab_keys, [pg.sw[i].text() for i in (0, 1)])
pg.tabs.setCurrentIndex(1); app.processEvents()
btns = [b.text() for b in pg.qlog.empty.findChildren(QPushButton)]
check("with no question the log says one sentence and has one button", pg.qlog.empty.isVisibleTo(w) and btns == ["Read answers..."]
      and not pg.qlog.table.isVisibleTo(w) and not pg.qlog.answer_btn.isVisibleTo(w), btns)
pg.tabs.setCurrentIndex(0); app.processEvents()
sent = dict(pg.send(os.path.join(tmp, "send1")))
check("three packets went out", sorted(sent) == ["Dana Ruiz", "Lee Okafor", "Sam Whitlow"], sorted(sent))


def tables(path, kind):
    return [t for t in docx.Document(path).tables if t.rows[0].cells[0].text.strip() == kind]


def labs(t):
    return [r.cells[0].text.strip().split("\n")[0] for r in t.rows[1:]]


sbt, ct, qt = tables(sent["Dana Ruiz"], "Storyboard"), tables(sent["Dana Ruiz"], "Call"), tables(sent["Dana Ruiz"], "Question")
heads = [t.rows[0].cells[1].text.strip() for t in qt]
check("every task is followed by its own box, A question for the proposal manager, empty", heads == [AQ.GENERAL, "SB-1", "DC-1"]
      and all(labs(t) == [AQ.BOX] and t.rows[1].cells[1].text.strip() == "" for t in qt), heads)
check("... and the task's own table is as it was", labs(sbt[0])[-1] == "A graphic idea" and labs(ct[0])[-1] == "Your answer", (labs(sbt[0]), labs(ct[0])))
check("Your assignment has one for anything general", qt[0].rows[0].cells[1].text.strip() == AQ.GENERAL
      and AQ.BOX in text_of(sent["Dana Ruiz"]).split(f">{AP.PARTS[1]}<")[0] and "top of your next file" in text_of(sent["Dana Ruiz"]))
r0 = AB.read(sent["Dana Ruiz"])
check("a packet as it went out holds no question, no answer, and its four storyboard boxes as before", r0["questions"] == [] and r0["answers"] == {}
      and set(r0["boxes"]["SB-1"]) == set(AB.KEYS), r0)


def fill(src_path, dst, boxes=None, answer=None, ask=None, author=None):
    """A returned packet: boxes typed in; ask = {"Storyboard" | "Call" | "Question": the question typed}."""
    d = docx.Document(src_path)
    for t in d.tables:
        kind, code = t.rows[0].cells[0].text.strip(), t.rows[0].cells[1].text.strip()
        for row_ in t.rows[1:]:
            lab = row_.cells[0].text.strip().split("\n")[0]
            if kind == "Storyboard" and boxes and lab in boxes:
                row_.cells[1].text = boxes[lab]
            if kind == "Call" and answer and lab == "Your answer":
                row_.cells[1].text = answer
            if kind == "Question" and ask and lab == AQ.BOX:
                which = "Storyboard" if code.startswith("SB-") else "Call" if code.startswith("DC-") else "Question"
                if which in ask:
                    row_.cells[1].text = ask[which]
    d.save(dst)
    if author:                                                   # the same file, as if another effort's packet
        import shutil
        z = zipfile.ZipFile(dst); parts = {n: z.read(n) for n in z.namelist()}; z.close()
        parts["docProps/custom.xml"] = parts["docProps/custom.xml"].replace(b"Dana Ruiz", author.encode())
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z2:
            for n, b in parts.items():
                z2.writestr(n, b)
    return dst


# ---------------------------------------------------------------- a packet comes back with only a question in it
dana1 = fill(sent["Dana Ruiz"], os.path.join(tmp, "dana1.docx"), ask={"Storyboard": "Which baseline do we  describe:\nthe 2024 one?"})
got = pg.read([dana1])
qs = AQ.items(pg.rec())
check("a packet can come back with only a question in it", got["questions"] == 1 and got["storyboards"] == 0 and got["answered"] == 0 and len(qs) == 1
      and AB.said(got) == "0 answers and 0 storyboards read back; 1 question added to the Question log.", (got, AB.said(got)))
q1 = qs[0]
check("the log says who asked, about which task and section, when, and Open", AQ.code_of(q1) == "Q-1" and q1["author"] == "Dana Ruiz" and q1["about"] == "SB-1"
      and q1["label"] == TA and q1["status"] == "Open" and q1["at"][:10] == days(0) and q1["text"] == "Which baseline do we describe:\nthe 2024 one?"
      and AQ.about_text(pg.rec(), q1) == f"Storyboard SB-1, {TA}", q1)
check("the storyboard was not touched by a question", SB.get(pg.rec(), TA)["status"] == "Not started" and SB.get(pg.rec(), TA)["message"] == "")
check("the tab says how many wait", pg.tabs.tabText(1) == "Question log (1)" and pg.qlog.line.text() == "1 question: 1 open.", (pg.tabs.tabText(1), pg.qlog.line.text()))
before = copy.deepcopy(pg.rec().data)
got = pg.read([dana1])
check("reading the same file twice changes nothing", got["questions"] == 0 and pg.rec().data == before and AB.said(got) == "0 answers and 0 storyboards read back.", AB.said(got))
other = fill(sent["Dana Ruiz"], os.path.join(tmp, "other.docx"), ask={"Question": "Who are you?"}, author="Mallory Vance")
got = pg.read([other])
check("a question from a packet this effort did not send is left, and said", got["questions"] == 0 and got["q_other"] == 1 and pg.rec().data == before
      and "1 question left, from a packet this effort did not send" in AB.said(got), AB.said(got))
lee1 = fill(sent["Lee Okafor"], os.path.join(tmp, "lee1.docx"), ask={"Question": "Is the Pink Team date firm?"})
sam1 = fill(sent["Sam Whitlow"], os.path.join(tmp, "sam1.docx"), answer="Twelve open risks, three high.", ask={"Call": "Do you want closed risks too?"})
got = pg.read([lee1, sam1])
qs = AQ.items(pg.rec())
check("a general question, and one asked at a data call beside its answer, are read in one go", got["questions"] == 2 and got["answered"] == 1 and len(qs) == 3
      and qs[1]["about"] == "" and AQ.about_text(pg.rec(), qs[1]) == "General" and qs[2]["about"] == "DC-2" and qs[2]["author"] == "Sam Whitlow"
      and DC.get(pg.rec(), c2)["status"] == "Answered" and DC.get(pg.rec(), c2)["answer"] == "Twelve open risks, three high.", (got, qs))
q2, q3 = qs[1], qs[2]

# ---------------------------------------------------------------- the tab, and an answer
pg.tabs.setCurrentIndex(1); app.processEvents()
L = pg.qlog
row0 = [L.table.item(0, c).text() for c in range(L.table.columnCount())]
check("the log lists each question: No., From, About, Asked, Status, Question, Answer", L.table.isVisibleTo(w) and not L.empty.isVisibleTo(w) and L.table.rowCount() == 3
      and [L.table.horizontalHeaderItem(c).text() for c in range(7)] == list(QL.COLS) and row0[:3] == ["Q-1", "Dana Ruiz", f"Storyboard SB-1, {TA}"]
      and row0[4] == "Open" and row0[6] == "", row0)
check("... with one button, Answer..., for the question picked", L.answer_btn.isVisibleTo(w) and not L.answer_btn.isEnabled() and L.answer() is False)
dlg = QL.AnswerDialog(L, pg.rec(), q1)
check("the answer window shows the question to read, a box for the answer and one tick for every author", dlg.question.isReadOnly()
      and "Which baseline" in dlg.question.toPlainText() and dlg.everyone.text() == "Send this answer to every author" and not dlg.everyone.isChecked()
      and dlg.windowTitle() == "Question Q-1")
check("Sam owes nothing now and has no section: no packet would go", "Sam Whitlow" not in AP.people(pg.rec(), M))
L.select(q1["id"]); app.processEvents()
ok = L.answer({"text": "Use the 2024 baseline.", "everyone": False})
L.select(q3["id"]); L.answer({"text": "Open risks only.", "everyone": False})
rec = pg.rec()
check("an answer makes the question Answered, and it waits for the next packet", ok and AQ.get(rec, q1["id"])["status"] == "Answered" and AQ.waiting(rec) == 2
      and L.line.text() == "3 questions: 1 open, 2 answered and waiting to go out with the next packet." and pg.tabs.tabText(1) == "Question log (1)", L.line.text())
ppl = AP.people(rec, M)
check("an answer waiting is a reason for a packet, even to an author who owes nothing", "Sam Whitlow" in ppl and AP.wanted(rec, M, "Sam Whitlow", ppl["Sam Whitlow"])
      and [q["id"] for q in AQ.riding(rec, "Dana Ruiz")] == [q1["id"]] and AQ.riding(rec, "Lee Okafor") == [])
pg.tabs.setCurrentIndex(0); pg.table.clearSelection(); app.processEvents()
sent2 = dict(pg.send(os.path.join(tmp, "send2")))
d2, s2, l2 = (text_of(sent2[n]) if n in sent2 else "" for n in ("Dana Ruiz", "Sam Whitlow", "Lee Okafor"))
check("the answer rides out at the top of the asking author's next packet", "Answers to questions" in d2 and "You asked (Storyboard SB-1" in d2
      and "Use the 2024 baseline." in d2 and d2.index("Answers to questions") < d2.index(AP.PARTS[0]) and "Open risks only." in s2 and "Nothing is owed right now" in s2)
check("... and to nobody else", "Use the 2024 baseline." not in l2 and "Open risks only." not in d2)
rec = pg.rec()
check("... and the question is then Applied", AQ.get(rec, q1["id"])["status"] == "Applied" and AQ.get(rec, q3["id"])["status"] == "Applied"
      and AP.last(rec, "Dana Ruiz")["answers"] == [q1["id"]] and AQ.get(rec, q2["id"])["status"] == "Open", AQ.counts(rec))
check("an answer rides once: Sam is owed no further packet", "Sam Whitlow" not in AP.people(rec, M) and AQ.riding(rec, "Dana Ruiz") == [])

# ---------------------------------------------------------------- one tick sends an answer to every author
AQ.answer(rec, q2["id"], "Yes: Pink Team is firm.", everyone=True)
pg.fill()
sent3 = dict(pg.send(os.path.join(tmp, "send3")))
d3, l3 = text_of(sent3["Dana Ruiz"]), text_of(sent3["Lee Okafor"])
rec = pg.rec()
check("one tick sends an answer to every author: the asker reads You asked, the others who asked", "You asked (General)" in l3 and "Lee Okafor asked (General)" in d3
      and "Yes: Pink Team is firm." in d3 and "Use the 2024 baseline." not in d3 and AQ.get(rec, q2["id"])["status"] == "Applied"
      and sorted(AQ.get(rec, q2["id"])["sent_to"]) == ["dana ruiz", "lee okafor"], AQ.get(rec, q2["id"]))
sent4 = dict(pg.send(os.path.join(tmp, "send4")))
check("... each once", all("Yes: Pink Team is firm." not in text_of(p) for p in sent4.values()))
AQ.answer(rec, q1["id"], "Use the 2025 baseline, not 2024.")
check("an answer changed after it went out goes out again", AQ.get(rec, q1["id"])["status"] == "Answered" and [q["id"] for q in AQ.riding(rec, "Dana Ruiz")] == [q1["id"]])
check("the same answer kept twice changes nothing", AQ.answer(rec, q1["id"], "Use the 2025  baseline, not 2024.") is False)
AQ.answer(rec, q1["id"], "")
check("an answer taken out makes the question Open again", AQ.get(rec, q1["id"])["status"] == "Open" and AQ.riding(rec, "Dana Ruiz") == [])
check("the questions are kept beside the sends, which alone are trimmed", set(rec.data[AP.KEY]) >= {"sends", "sb", "questions"} and len(rec.data[AP.KEY]["questions"]) == 3)

# ---------------------------------------------------------------- ask for a returned storyboard again
FULL = {"Key message": "One team, one bus, no single point of failure.", "Approach": "Step one: baseline the design.",
        "Features, benefits and proof": "Twin bus | No single point of failure | Flown on Osprey", "A graphic idea": "A timeline of the three test events."}
pg.fill()
check("a storyboard not back yet cannot be asked for again", AB.ask_again(pg.rec(), TA, "x") is False and AB.again(pg.rec(), "SB-1") is None)
dana4 = fill(sent4.get("Dana Ruiz") or sent3["Dana Ruiz"], os.path.join(tmp, "dana4.docx"), FULL)
got = pg.read([dana4])
pg.select("Dana Ruiz"); app.processEvents()
item = next(x for x in pg.calls if "code" in x)
check("Dana's storyboard is back: Ready for review", got["ready"] == 1 and item["back"] and SB.get(pg.rec(), TA)["status"] == "Ready for review"
      and AP.owed(pg.rec(), M, "Dana Ruiz", AP.people(pg.rec(), M)["Dana Ruiz"])["storyboards"] == [])
ok = pg.ask_again(item, "Add the  test schedule to the approach.")
pg.select("Dana Ruiz"); app.processEvents()
item = next(x for x in pg.calls if "code" in x)
status = next(pg.items.item(r, 1).text() for r in range(pg.items.rowCount()) if pg.items.item(r, 0).text() == "Storyboard SB-1")
check("Ask for it again sets it back: owed again, Out on its lead's row", ok and SB.get(pg.rec(), TA)["status"] == "Drafting" and not item["back"]
      and status.startswith("Out, begun") and AB.again(pg.rec(), "SB-1")["note"] == "Add the test schedule to the approach."
      and SB.get(pg.rec(), TA)["message"] == FULL["Key message"]
      and AP.owed(pg.rec(), M, "Dana Ruiz", AP.people(pg.rec(), M)["Dana Ruiz"])["storyboards"] == [TA], (status, item))
pg.table.clearSelection(); app.processEvents()
sent5 = dict(pg.send(os.path.join(tmp, "send5")))
d5 = text_of(sent5["Dana Ruiz"])
check("the next packet asks for it again and says why, at the top and at the task", "SB-1: the storyboard for 1.1 Technical Approach is asked for again: Add the test schedule to the approach." in d5
      and "Asked for again: " in d5 and "SB-1: the storyboard for" in d5.split(f">{AP.PARTS[1]}<")[0] and FULL["Key message"] in d5)
before = copy.deepcopy(pg.rec().data)
check("the file back as it went out changes nothing: it is still asked for", pg.read([sent5["Dana Ruiz"]])["storyboards"] == 0 and pg.rec().data == before)
again = dict(FULL); again["Approach"] = "Step one: baseline the design. Step two: the test schedule, three events."
got = pg.read([fill(sent5["Dana Ruiz"], os.path.join(tmp, "dana5.docx"), again)])
check("changed and sent back, it is Ready for review and no longer asked for again", got["ready"] == 1 and SB.get(pg.rec(), TA)["status"] == "Ready for review"
      and AB.again(pg.rec(), "SB-1") is None and "test schedule, three events" in SB.get(pg.rec(), TA)["approach"])
SB.save(pg.rec(), TA, status="Approved")
check("an Approved storyboard is never set back", AB.ask_again(pg.rec(), TA, "x") is False and SB.get(pg.rec(), TA)["status"] == "Approved")
cmds = [b.text() for b in pg.bar.visible_commands()]
check("the Authors tab has no new control: Send author packets..., Read answers..., and Add people... under More (4.319.0)", cmds[:2] == ["Send author packets...", "Read answers..."]
      and len(cmds) <= 5 and pg.bar.action("Add people...") is not None and not pg.a_call.isVisible(), cmds)

w.close()
n = sum(checks)
print(f"QT QUESTION LOG 4.102.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
