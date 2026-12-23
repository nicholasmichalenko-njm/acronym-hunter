"""4.100.0, the author packet goes out (step A2 of the setup-to-the-author-packet direction; UX decisions 94, 101, 93,
95, 96), offscreen, on an effort read from the fictional RFP. Authors' main button is Send author packets...; one Word
file per author, named as decision 101 says, in three parts in the order an author works; a storyboard task for each
section the author leads, in a box with its code, the customer's words first and a question as each prompt; the data
calls in the box Read answers... reads; the same depth for every author; a second packet asks only for what is still
owed and says what changed; each send is kept in the effort record; "Kickoff packets..." is gone and Setup's entry
opens Authors. Fictional content only."""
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
import authorpacket as AP, storyboard as SB, branding as BR, walloftruth as WT, docxw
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
when = datetime.datetime(2026, 11, 17, 9, 30)
check("the file's name is decision 101's", AP.file_name("Kestrel", "Dana Ruiz", when) == "Kestrel - Author packet for Dana Ruiz 2026-11-17.docx",
      AP.file_name("Kestrel", "Dana Ruiz", when))
s1 = {"due": "Dec 15", "sections": {"1.1 A": {"role": "Lead", "words": "aa", "pages": "6", "due": "2026-12-01"},
                                    "1.2 B": {"role": "Writer", "words": "bb", "pages": "", "due": ""}}, "calls": ["DC-1"]}
s2 = {"due": "Dec 18", "sections": {"1.1 A": {"role": "Lead", "words": "ab", "pages": "8", "due": "2026-12-03"},
                                    "1.3 C": {"role": "Writer", "words": "cc", "pages": "", "due": ""}}, "calls": ["DC-1", "DC-4"]}
ch = AP.changes(s1, s2)
check("what changed between two packets, in plain lines", ch == ["The proposal is now due Dec 18.", "1.1 A: the customer's words placed in it changed.",
      "1.1 A: the page budget is now 8.", "1.1 A: now due 2026-12-03.", "1.3 C: new for you (Writer).", "1.2 B: no longer yours.", "Data call DC-4: new."], ch)
check("... nothing changed, and a first packet, say nothing", AP.changes(s1, s1) == [] and AP.changes(None, s1) == [])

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
cmds = [b.text() for b in pg.bar.visible_commands()]
check("the bar: one main button, Send author packets..., then Read answers...; Send data calls... is gone",
      cmds[:2] == ["Send author packets...", "Read answers..."] and "Send data calls..." not in cmds and pg.bar.main.text() == "Send author packets..."
      and pg.bar.action("Add people...") is not None and not pg.a_call.isVisible() and len(cmds) <= 5, cmds)
c1 = pg.add({"question": "Past performance on Osprey", "section": TA, "owner": "Dana Ruiz", "due": days(-2)})
c3 = pg.add({"question": "Risk register", "section": RISK, "owner": "Sam Whitlow", "due": days(3)})
pg.table.clearSelection(); app.processEvents()
out_dir = os.path.join(tmp, "send1")
sent = pg.send(out_dir)
names = {n: p for n, p in sent}
check("with no row picked: a packet for everyone who leads or writes a section or owns an open data call",
      sorted(names) == ["Dana Ruiz", "Lee Okafor", "Sam Whitlow"] and all(os.path.isfile(p) for p in names.values()), sent)
today = datetime.date.today().isoformat()
check("each file is named \"<effort> - Author packet for <name> <date>\"", os.path.basename(names["Dana Ruiz"]) == f"Kestrel - Author packet for Dana Ruiz {today}.docx",
      os.path.basename(names["Dana Ruiz"]))
z = zipfile.ZipFile(names["Dana Ruiz"])
dana = z.read("word/document.xml").decode("utf-8")
props = z.read("docProps/custom.xml").decode("utf-8")
hf = "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("word/header") or n.startswith("word/footer"))
check("the file says what it is and whose it is, in its properties (so the macros can leave it alone)",
      "StationkeeperAuthorPacket" in props and "Dana Ruiz" in props and "Kestrel" in props, props[-300:])
check("the effort's marking at the top and bottom of every page", hf.count("CUI") >= 2, hf.count("CUI"))
i1, i2, i3 = (dana.find(f">{p}<") for p in AP.PARTS)
check("three parts, in the order an author works: Your assignment, Your tasks, What you need to know", 0 < i1 < i2 < i3, (i1, i2, i3))
check("Your assignment: the sections with role, pages and due date, and a numbered list of what to hand back",
      "What to hand back" in dana and "6 pages" in dana and days(4) in dana and f"SB-1: the storyboard for {TA}" in dana
      and "DC-1: Past performance on Osprey" in dana and days(-2) in dana and dana.find("What to hand back") < i2)
check("... the kickoff packet's name is gone from the file", "KICKOFF" not in dana.upper())
import docx
D = docx.Document(names["Dana Ruiz"])
sbt = [t for t in D.tables if t.rows[0].cells[0].text.strip() == AP.SB_HEAD]
labs = [r.cells[0].text.split("\n")[0] for r in sbt[0].rows] if sbt else []
check("Your tasks: one storyboard box for the section Dana leads, with its code", len(sbt) == 1 and sbt[0].rows[0].cells[1].text.strip() == "SB-1", labs)
check("... the customer's words first, then Key message, Approach, Features with benefit and proof, A graphic idea (decision 93)",
      labs == ["Storyboard", "The customer's words", "Key message", "Approach", "Features, benefits and proof", "A graphic idea"], labs)
check("... the customer's words are in the box, and it says they are not read back",
      "describe its technical approach" in sbt[0].rows[1].cells[1].text and "not read back" in sbt[0].rows[1].cells[0].text)
check("... each box has a short question as its prompt, and the task says what done looks like (decisions 94, 96)",
      all(p in dana for _k, _l, p in AP.BOXES) and AP.DONE_SB in dana and AP.DONE_DC in dana)
calls = [t for t in D.tables if t.rows[0].cells[0].text.strip() == "Call"]
check("... storyboards first, then the data call, in the box Read answers... reads", len(calls) == 1 and calls[0].rows[0].cells[1].text.strip() == "DC-1"
      and dana.find(">Storyboard<") < dana.find(">Call<"))
check("What you need to know: the customer's words with where each is, the page budget and the effort's facts",
      "Section_L_print.pdf" in dana[i3:] and "Buses delivered" in dana[i3:] and "What the customer asks for" in dana[i3:])
check("no worked example is in the packet (none exists, and the app never invents one)", "worked example" not in dana.lower())
lee = text_of(names["Lee Okafor"])
Dl = docx.Document(names["Lee Okafor"])
lsb = [t for t in Dl.tables if t.rows[0].cells[0].text.strip() == AP.SB_HEAD]
check("the same depth for every author: Lee leads 1.2 Risk (one storyboard, SB-2) and writes in 1.1 (no second storyboard)",
      len(lsb) == 1 and lsb[0].rows[0].cells[1].text.strip() == "SB-2" and f"Storyboard: {RISK}" in lee and "Writer" in lee
      and all(p in lee for p in AP.PARTS) and "What the customer asks for" in lee)
check("... a storyboard already begun goes out with what it holds", "Risk is retired before it costs schedule" in lsb[0].rows[2].cells[1].text)
sam = text_of(names["Sam Whitlow"])
check("an author with a data call and no section: the assignment and the task, nothing else", "DC-2: Risk register" in sam and ">Call<" in sam
      and ">Storyboard<" not in sam and f">{AP.PARTS[2]}<" not in sam)
rec = pg.rec()
check("a data call not sent yet goes out with the packet", DC.get(rec, c1)["status"] == "Sent" and DC.get(rec, c3)["status"] == "Sent"
      and pg.line.text() == "3 authors: 4 out, 0 back, 1 late (Dana Ruiz).", pg.line.text())     # 4.101.0: two storyboards are out too
x = AP.last(rec, "dana  ruiz")
check("the send is kept in the effort record: who, when, the file and its tasks", x is not None and x["storyboards"] == ["SB-1"] and x["calls"] == ["DC-1"]
      and x["file"] == os.path.basename(names["Dana Ruiz"]) and len(AP.sends(rec)) == 3, x)
check("... a section's code never changes", AP.sb_code(rec, TA) == "SB-1" and AP.sb_code(rec, RISK) == "SB-2")
pg.select("Dana Ruiz"); app.processEvents()
check("picking an author says when their packet was last sent", pg.who.text() == "Dana Ruiz: 2 items" and pg.sent.text() == f"Packet last sent {saydate.day(today)}." and pg.sent.isVisibleTo(w), pg.sent.text())

# a returned packet: Sam's answer typed into the Your answer box
back = os.path.join(tmp, "sam_back.docx")
d = docx.Document(names["Sam Whitlow"])
for t in d.tables:
    for row_ in t.rows:
        if row_.cells[0].text.strip() == "Your answer":
            row_.cells[1].text = "Twelve open risks, three high."
d.save(back)
got = pg.read([back])
check("Read answers... takes a returned packet: Sam's data call is back", got and got["answered"] == 1 and DC.get(pg.rec(), c3)["status"] == "Answered"
      and pg.line.text() == "3 authors: 3 out, 1 back, 1 late (Dana Ruiz).", (got, pg.line.text()))

# a second send
pg.select("Sam Whitlow"); app.processEvents()
check("an author who owes nothing and has no section gets no second packet", pg.send(os.path.join(tmp, "send2")) == [] and not os.path.isdir(os.path.join(tmp, "send2")))
pg.select("Dana Ruiz"); app.processEvents()
again = pg.send(os.path.join(tmp, "send3"))
d2 = text_of(again[0][1]) if again else ""
check("a second packet to an author who still owes: it says nothing changed and asks for what is still owed",
      [n for n, _p in again] == ["Dana Ruiz"] and f"Changed since your last file ({today})" in d2 and "Nothing changed." in d2
      and "SB-1: the storyboard" in d2 and "DC-1: Past performance" in d2)
rec = pg.rec()
SB.save(rec, TA, status="Ready for review")
DC.update(rec, c1, answer="Three contracts since 2022.")
pg.refresh(); pg.select("Dana Ruiz"); app.processEvents()
check("with the storyboard ready and the data call answered, nothing is owed and nothing changed: no packet",
      pg.send(os.path.join(tmp, "send4")) == [])
SD.setup_of(M)["due"][TA] = days(9); PB.set_pages(M, TA, 8)
third = pg.send(os.path.join(tmp, "send5"))
d3 = text_of(third[0][1]) if third else ""
check("when what the last packet said has changed, the next one goes out and starts with what changed",
      [n for n, _p in third] == ["Dana Ruiz"] and f"{TA}: the page budget is now 8." in d3 and f"{TA}: now due {days(9)}." in d3
      and d3.find("Changed since your last file") < d3.find(f">{AP.PARTS[0]}<"), d3[:200])
check("... it asks for nothing that is no longer owed", "Nothing is owed right now" in d3 and f">{AP.PARTS[1]}<" not in d3 and ">SB-1<" not in d3 and AP.DONE_SB not in d3)

# how the section is scored shows only where the effort says it
import kickoff as KO
pack = KO.section_pack(pg.rec(), M, TA)
dd = docxw.Doc(); AP.storyboard_task(dd, pg.rec(), M, TA, dict(pack, factors=""))
de = docxw.Doc(); AP.storyboard_task(de, pg.rec(), M, TA, dict(pack, factors="M.2 Technical approach\nM.3 Risk"))
check("the scoring line shows only when a factor is tied to the section's requirements", "How the customer will score" not in "".join(dd.body)
      and "How the customer will score this section: " in "".join(de.body) and "M.2 Technical approach; M.3 Risk" in "".join(de.body))

# the kickoff packet is retired as a name
w.go("structure"); app.processEvents()
bar = w.setups_page.bar
check("Setup's Export has Send author packets... and no Kickoff packets...", bar.action("Send author packets...") is not None
      and bar.action("Kickoff packets...") is None)
w.structure_page.kickoff(); app.processEvents()
check("... and it opens Authors, a tab of the Overview (4.117.0)", w.stack.currentWidget() is pg and w.page_title.text() == "Overview", w.page_title.text())
import kickoff
check("the kickoff packet's own writer is gone", not hasattr(kickoff, "write_all") and not hasattr(kickoff, "write"))

w.close()
n = sum(checks)
print(f"QT AUTHOR PACKET 4.100.0 {'PASS' if n == len(checks) else 'FAIL'} ({n}/{len(checks)})")
sys.stdout.flush()
__import__("hangguard").end(0 if n == len(checks) else 1)
