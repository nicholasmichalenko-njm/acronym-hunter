"""4.101.0, the author packet comes back (step A3 of the setup-to-the-author-packet direction; UX decisions 93, 94),
offscreen, on an effort read from the fictional RFP. Read answers... reads a returned packet in one go: the data call
answer and the storyboard boxes, each by its code. A storyboard with all four boxes filled becomes Ready for review and
is no longer asked for; one partly filled is Drafting and still owed. The customer's words are never read. Reading a
file twice changes nothing; an empty box and a box left as it went out change nothing; an Approved storyboard, a code
this effort never gave, a packet it did not send and a section no longer in the outline are left and said. Storyboards
that went out are on their lead's row: Out, Back and Late. Fictional content only."""
import datetime, os, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["AH_TEST"] = "1"
os.environ["SK_SHRED_CLASSIC"] = "1"
os.environ["SK_SANDBOX_TEMP"] = "temp_qt"
import app_gui as A
import saydate
tmp = tempfile.mkdtemp()
A.CONFIG_DIR = os.path.join(tmp, "appconfig"); os.makedirs(A.CONFIG_DIR)
A.SETTINGS_FILE = os.path.join(tmp, "settings.json"); A.CHOICES_FILE = os.path.join(tmp, "choices.json")
import effort as E, workspace as W, office_pdf as OP, setupdoc as SD, datacalls as DC, pagebudget as PB, effortrec as RR
import authorpacket as AP, authorback as AB, authorsout as AO, storyboard as SB, branding as BR, walloftruth as WT, docxw
OP.available = lambda: False
from PySide6.QtWidgets import QApplication, QMessageBox
QMessageBox.information = staticmethod(lambda *a, **k: None)
from skqt import design as theme, modes
from skqt import mainwin as MW

checks = []


def check(name, ok, info=""):
    checks.append(bool(ok)); print("PASS" if ok else "FAIL", name, info if not ok else "")


def days(n):
    return (datetime.date.today() + datetime.timedelta(days=n)).isoformat()


def text_of(path):
    return zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")


# ---------------------------------------------------------------- the logic alone
import copy, docx
fx = AB.features("Twin bus | No single point of failure | Flown on Osprey\n\n  Hot spare |  Faster recovery\nJust a feature")
check("a features box is read one per line: what we offer | what the customer gains | the proof",
      fx == [{"feature": "Twin bus", "benefit": "No single point of failure", "proof": "Flown on Osprey"},
             {"feature": "Hot spare", "benefit": "Faster recovery", "proof": ""}, {"feature": "Just a feature", "benefit": "", "proof": ""}], fx)
check("the same words always compare the same, however they are spaced", AB.mark("approach", "Step one.\n\n  Step  two. ") == AB.mark("approach", "Step one.\nStep two.")
      and AB.mark("message", "One\nthing") == AB.mark("message", "One thing") and AB.norm("features", AB.norm("features", "a | b")) == AB.norm("features", "a | b"))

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
pg.table.clearSelection(); app.processEvents()
sent = dict(pg.send(os.path.join(tmp, "send1")))
rec = pg.rec()
x = AP.last(rec, "Dana Ruiz")
check("a send keeps a short mark of what each storyboard box held", set(x.get("sb_sent", {})) == {"SB-1"} and set(x["sb_sent"]["SB-1"]) == set(AB.KEYS)
      and AP.last(rec, "Lee Okafor")["sb_sent"]["SB-2"]["message"] == AB.mark("message", "Risk is retired before it costs schedule"), x.get("sb_sent"))
check("a storyboard that went out is on its lead's row: Out", pg.line.text() == "2 authors: 3 out, 0 back, 0 late.", pg.line.text())


def fill(src_path, dst, boxes=None, answer=None, words=None):
    """A returned packet: the boxes typed in (a list is one paragraph per line, as Enter makes in Word)."""
    d = docx.Document(src_path)
    for t in d.tables:
        kind = t.rows[0].cells[0].text.strip()
        for row_ in t.rows[1:]:
            lab = row_.cells[0].text.strip().split("\n")[0]
            if kind == "Storyboard" and boxes and lab in boxes:
                v = boxes[lab]
                row_.cells[1].text = v[0] if isinstance(v, list) else v
                for more in (v[1:] if isinstance(v, list) else []):
                    row_.cells[1].add_paragraph(more)
            if kind == "Storyboard" and words and lab == AP.WORDS:
                row_.cells[1].text = words
            if kind == "Call" and answer and lab == "Your answer":
                row_.cells[1].text = answer
    d.save(dst)
    return dst


FULL = {"Key message": "One team, one bus, no single point of failure.",
        "Approach": ["Step one: baseline the design.", "Step two: test early."],
        "Features, benefits and proof": "Twin bus | No single point of failure | Flown on Osprey\nHot spare | Faster recovery | Test report 12",
        "A graphic idea": "A timeline of the three test events."}
words_before = a["text"]
dana = fill(sent["Dana Ruiz"], os.path.join(tmp, "dana_back.docx"), FULL, answer="Three contracts since 2022.", words="The Offeror may do as it likes.")
r = AB.read(dana)
check("a returned packet says whose it is, and its boxes are found by their code", r["props"].get("Author") == "Dana Ruiz" and list(r["boxes"]) == ["SB-1"]
      and set(r["boxes"]["SB-1"]) == set(AB.KEYS) and r["answers"] == {"DC-1": "Three contracts since 2022."}, r)
got = pg.read([dana])
sb = SB.get(pg.rec(), TA)
check("Read answers... reads the packet in one go: the data call answer and the storyboard", got["answered"] == 1 and got["storyboards"] == 1 and got["ready"] == 1
      and DC.get(pg.rec(), c1)["status"] == "Answered", got)
check("... each box is on the section's storyboard: key message, approach, a graphic idea", sb["message"] == FULL["Key message"]
      and sb["approach"] == "Step one: baseline the design.\nStep two: test early." and sb["graphics"] == FULL["A graphic idea"], sb)
check("... features with their benefit and proof, one per line", sb["features"] == [{"feature": "Twin bus", "benefit": "No single point of failure", "proof": "Flown on Osprey"},
      {"feature": "Hot spare", "benefit": "Faster recovery", "proof": "Test report 12"}], sb["features"])
check("... all four boxes filled: the storyboard is Ready for review, and it says who filled it", sb["status"] == "Ready for review" and sb["by"] == "Dana Ruiz, by author packet", sb)
check("... the customer's words are never read back: a change to them does not reach the effort", a["text"] == words_before
      and "may do as it likes" not in str(pg.rec().data.get("storyboards")))
check("the status line says what was read", AB.said(got) == "1 answer and 1 storyboard read back (1 ready for review).", AB.said(got))
check("Dana's row: nothing out, two back", pg.line.text() == "2 authors: 1 out, 2 back, 0 late.", pg.line.text())
pg.select("Dana Ruiz"); app.processEvents()
items = [(pg.items.item(k, 0).text(), pg.items.item(k, 1).text(), pg.items.item(k, 3).text()) for k in range(pg.items.rowCount())]
check("... her items: the storyboard and the data call, both Back", pg.who.text() == "Dana Ruiz: 2 items" and ("Storyboard SB-1", "Back", TA) in items
      and ("Data call DC-1", "Back", TA) in [(i[0], i[1], TA) for i in items], items)
k = next(k for k in range(pg.items.rowCount()) if pg.items.item(k, 0).text() == "Storyboard SB-1")
pg.items.selectRow(k)
seen = pg.open_item({})
check("... the storyboard opens to show what it holds", isinstance(seen, str) and "One team, one bus" in seen and "Twin bus | No single point of failure | Flown on Osprey" in seen
      and "Status: Ready for review" in seen, seen)

before = copy.deepcopy(pg.rec().data)
again = pg.read([dana])
check("reading the same file twice changes nothing", again["answered"] == 0 and again["storyboards"] == 0 and pg.rec().data == before, again)
check("a storyboard that is ready is no longer asked for", not AP.owed(pg.rec(), M, "Dana Ruiz", AP.people(pg.rec(), M)["Dana Ruiz"])["storyboards"]
      and pg.send(os.path.join(tmp, "send_dana2")) == [])

# ---- a storyboard partly filled: still owed; a box left as it went out is left alone
lee = fill(sent["Lee Okafor"], os.path.join(tmp, "lee_back.docx"), {"Approach": "Rank every risk each week."})
got = pg.read([lee])
sb = SB.get(pg.rec(), RISK)
check("a storyboard partly filled is Drafting and still owed", got["storyboards"] == 1 and got["ready"] == 0 and sb["status"] == "Drafting"
      and sb["approach"] == "Rank every risk each week." and sb["message"] == "Risk is retired before it costs schedule"
      and AP.owed(pg.rec(), M, "Lee Okafor", AP.people(pg.rec(), M)["Lee Okafor"])["storyboards"] == [RISK], (got, sb))
pg.select("Lee Okafor"); app.processEvents()
check("... on the row it is still Out, and its item says it is begun", pg.line.text() == "2 authors: 1 out, 2 back, 0 late."
      and ("Storyboard SB-2", "Out, begun") in [(pg.items.item(k, 0).text(), pg.items.item(k, 1).text()) for k in range(pg.items.rowCount())], pg.line.text())
SB.save(pg.rec(), RISK, message="Risk is retired early, with margin")
got = pg.read([lee])
check("a box that came back as it went out is the author leaving it alone: what the effort changed since stays",
      got["storyboards"] == 0 and SB.get(pg.rec(), RISK)["message"] == "Risk is retired early, with margin", got)
check("an empty box never empties what the effort holds", SB.get(pg.rec(), RISK)["approach"] == "Rank every risk each week."
      and pg.read([fill(sent["Lee Okafor"], os.path.join(tmp, "lee_empty.docx"), {"Key message": "", "Approach": ""})])["storyboards"] == 0
      and SB.get(pg.rec(), RISK)["message"] == "Risk is retired early, with margin")

SD.setup_of(M).setdefault("due", {})[RISK] = days(-1)
pg.refresh(); app.processEvents()
check("past its section's date, a storyboard still out is Late, and its author is first", pg.line.text() == "2 authors: 1 out, 2 back, 1 late (Lee Okafor)."
      and pg.table.item(0, 0).text() == "Lee Okafor" and pg.table.item(0, 3).text() == "1" and pg.table.item(0, 5).text() == saydate.day(days(-1)), pg.line.text())
SD.setup_of(M)["due"][RISK] = "Pink Team"
pg.refresh(); app.processEvents()
check("... a due date that is a stage's name is never late", pg.line.text() == "2 authors: 1 out, 2 back, 0 late.", pg.line.text())

pg.select("Lee Okafor"); app.processEvents()
second = dict(pg.send(os.path.join(tmp, "send_lee2")))
d2 = text_of(second["Lee Okafor"]) if second else ""
check("the next packet asks for the storyboard again, with what it holds now", "SB-2: the storyboard" in d2 and "Rank every risk each week." in d2
      and "Risk is retired early, with margin" in d2, list(second))
lee2 = fill(second["Lee Okafor"], os.path.join(tmp, "lee_back2.docx"), {"Features, benefits and proof": "Weekly ranking | No surprise at the gate | Used on Osprey",
                                                                        "A graphic idea": "A burn-down of open risks."})
got = pg.read([lee2])
sb = SB.get(pg.rec(), RISK)
check("filled in over two files, it is Ready for review once all four boxes hold something", got["ready"] == 1 and sb["status"] == "Ready for review"
      and sb["message"] == "Risk is retired early, with margin" and sb["approach"] == "Rank every risk each week." and len(sb["features"]) == 1, (got, sb))
check("every storyboard and data call is back", pg.line.text() == "2 authors: 0 out, 3 back, 0 late.", pg.line.text())
check("... which box came back, from whom and in which file is kept", pg.rec().data[AP.KEY]["back"]["SB-2"]["author"] == "Lee Okafor"
      and pg.rec().data[AP.KEY]["back"]["SB-2"]["file"] == "lee_back2.docx" and pg.rec().data[AP.KEY]["back"]["SB-2"]["boxes"] == ["approach", "features", "graphics"],
      pg.rec().data[AP.KEY].get("back"))

# ---- what is left alone, and said
SB.save(pg.rec(), TA, status="Approved")
changed = fill(sent["Dana Ruiz"], os.path.join(tmp, "dana_late.docx"), dict(FULL, **{"Key message": "A different message."}))
got = pg.read([changed])
check("an Approved storyboard is never changed by a file, and the status line says so", got["storyboards"] == 0 and got["approved"] == ["SB-1"]
      and SB.get(pg.rec(), TA)["message"] == FULL["Key message"] and "already approved, not changed: SB-1" in AB.said(got), AB.said(got))
SB.save(pg.rec(), TA, status="Ready for review")
r = AB.read(changed)
r["props"]["Author"] = "Pat Nobody"
got = AB.apply_boxes(pg.rec(), M, r)
check("a packet this effort did not send to that author is refused", got["other"] == ["SB-1"] and not got["read"] and SB.get(pg.rec(), TA)["message"] == FULL["Key message"], got)
r = AB.read(changed)
r["boxes"] = {"SB-9": r["boxes"]["SB-1"]}
got = AB.apply_boxes(pg.rec(), M, r)
check("a code this effort never gave is not in this effort", got["unknown"] == ["SB-9"] and not got["read"], got)


class Gone:
    outline = []


got = AB.apply_boxes(pg.rec(), Gone(), AB.read(changed))
check("a storyboard whose section is no longer in the outline is left, and said", got["gone"] == ["SB-1"] and not got["read"]
      and "its section is no longer in the outline: SB-1" in AB.said({"answered": 0, "storyboards": 0, "ready": 0, "unknown": [], "other": [], "gone": ["SB-1"], "approved": [], "unread": 0}), got)
bad = os.path.join(tmp, "not_word.docx")
open(bad, "w").write("not a Word file")
got = pg.read([bad, changed])
check("a file that cannot be read is counted and the others are still read", got["unread"] == 1 and got["storyboards"] == 1
      and SB.get(pg.rec(), TA)["message"] == "A different message." and AB.said(got).endswith("1 file could not be read."), AB.said(got))
r = AB.read(changed)
r["props"] = {}
check("a table copied into a file with no packet properties is still read by its code", AB.apply_boxes(pg.rec(), M, dict(r, boxes={"SB-1": {"message": "Copied over."}}))["read"] == ["SB-1"])
old = pg.rec()
for s_ in old.data[AP.KEY]["sends"]:
    s_.pop("sb_sent", None)
old.save()
before = copy.deepcopy(pg.rec().data)
check("a packet sent by 4.100.0, which kept no marks, is read too: a box that says what the effort has changes nothing",
      pg.read([lee2])["storyboards"] == 0 and pg.rec().data == before)
cmds = [b.text() for b in pg.bar.visible_commands()]
check("the page has no new control: Send author packets..., Read answers..., and Add people... under More (4.319.0)", cmds[:2] == ["Send author packets...", "Read answers..."]
      and len(cmds) <= 5 and pg.bar.action("Add people...") is not None and not pg.a_call.isVisible(), cmds)

w.close()
n = sum(checks)
print(f"QT AUTHOR BACK 4.101.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
