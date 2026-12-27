"""The customer's papers, read and used out of order: S02, S05 to S08, S15, S16, S30, S33, S35."""
import difflib
import os
import time

from blocks import add_documents, left, new_effort, new_versions, page, rows, shred, versions_added, set_all
from run import scenario
from scripts.customer import L, RFP, SOW
from scripts.drafts import VOL, draft

READ_ALL = ((RFP + L, L), (RFP + "Section M Evaluation Factors.pdf", "Section M Evaluation Factors.pdf"), (RFP + SOW, SOW),
            (RFP + "Attachment J-8 Security Requirements (scanned).pdf", "Attachment J-8 Security Requirements (scanned).pdf"))
KEEP = {"R", "RI", "S", "D", "E", "MAY"}    # the answer key's labels that a person keeps; G, I and HEADING are not ours, and
                                            # what F says (how to format and submit) goes to the customer's rules, not to the matrix


def open_in_shred(ui, name):
    page(ui, "Shred")
    ui.settle()
    now = "Pick a document to shred" if ui.has("Pick a document to shred", kind="chooser") else next(
        t for k, t, _on in ui.screen() if k == "chooser")
    ui.choose(now, os.path.splitext(name)[0], part=True)
    ui.wait_for("Extracting", 900, gone=True)              # a scan is read page by page
    ui.wait_for("Marked in this document", 240)


@scenario("S02", "Start at red team with only a draft, Section L comes last", 900)
def s02(r):
    ui = r.ui
    with r.step("An effort with only the Red team draft", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(VOL + "Red team.docx")], "Deliverable Draft")
    with r.step("Acronyms reads it with no customer document"):
        page(ui, "Decide")
        ui.click("Check it")
        ui.wait_for("to decide", 240)
        r.note("Acronyms", r.read())
    with r.step("Submission Check and Shred say what is missing"):
        page(ui, "Submission Check")
        r.note("Submission Check with no Section L", r.read())
        page(ui, "Shred")
        r.note("Shred with no customer document", r.read())
    with r.step("Section L comes in last and its volumes appear"):
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
        open_in_shred(ui, L)
        page(ui, "Submission Check")
        r.shows("Volume", "Submission Check knows the volumes now")
        r.note("Submission Check with Section L", r.read())


@scenario("S05", "The capture team's own matrix", 600)
def s05(r):
    ui = r.ui
    with r.step("Add the workbook and look for a way to bring it in", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f("Capture team compliance matrix (existing).xlsx"), r.f(RFP + L)])
        page(ui, "Matrix")
        r.note("Matrix with an existing matrix in Documents", r.read())
    with r.step("The matrix can be brought in"):
        way = [t for k, t, _on in ui.screen() if k == "button" and ("bring" in t.lower() or "existing" in t.lower())]
        r.check("There is a way in on Matrix", bool(way), r.read(), "a button that takes the capture team's workbook")


@scenario("S06", "The outline workbook the team already has", 600)
def s06(r):
    ui = r.ui
    with r.step("Bring the outline in on Setup", must=True):
        new_effort(r, "C2RS")
        page(ui, "Setup")
        ui.click("Bring in an outline...")
        ui.pick_files(r.f("C2RS Outline (team outline workbook).xlsx"))
        ui.settle()
        r.note("What it shows first", r.read())
    with r.step("The sections are there, front matter too"):
        for b in ("Use this structure", "Use these sections"):
            if ui.has(b, kind="button", part=False):
                ui.click(b, kind="button")
                ui.settle()
                break
        got = r.read()
        for h in ("Technical Approach", "Mission Architecture", "Vehicle Design", "Cross-Reference Matrix"):
            r.check("In the setup: " + h, h in got, got, h, "Outline key")


@scenario("S07", "How well the shred reads: each file against the answer key", 1800, slow=True)
def s07(r):
    ui = r.ui
    with r.step("Four files are read and every suggestion taken", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(p) for p, _n in READ_ALL], "Customer Doc")
        for _p, name in READ_ALL:
            took = shred(ui, name, scan=420 if "(scanned)" in name else 0)
            r.note("Taken, marked Not a Requirement: " + name, took)
            r.check("Suggestions are offered on " + name, took[0] > 0, took, "each document opened, not only the first")
    page(ui, "Overview")
    ui.settle()
    with r.step("Scored against the key"):
        for _p, name in READ_ALL:
            score(r, name)


def plain(t):
    return " ".join(str(t or "").lower().replace("\u2019", "'").split())


def score(r, name):
    """Recall and what else was kept, by the words: the app's own matrix workbook against the Shred answer key."""
    import openpyxl
    p = r.made("C2RS_Compliance_Matrix.xlsx")
    scan = "(scanned)" in name
    end = time.time() + 40
    while time.time() < end and time.time() - os.path.getmtime(p) < 6:       # the last marks are saved a few seconds after they are made
        r.ui.settle()
        time.sleep(1)
    while True:                                   # and the last document's rows a little after the others'
        rows_ = list(openpyxl.load_workbook(p, read_only=True)["Compliance Matrix"].iter_rows(values_only=True))
        c = {h: i for i, h in enumerate(rows_[0])}
        if time.time() > end or any(x[c["Source file"]] == name for x in rows_[1:]):
            break
        r.ui.settle()
        time.sleep(1)
    kept = [plain(x[c["Requirement"]]) for x in rows_[1:] if x[c["Source file"]] == name and (scan or x[c["Decision"]] == "Keep")]
    # A scan is scored on what was read: the app asks about a doubtful reading (Review), and this script marks those Not a Requirement.
    want = [x for x in r.key("Shred answer key", Document=name) if x["Label"] in KEEP and x["Effort"] == "Effort A"]
    miss, used = [], set()
    for w in want:
        t = plain(w["Text"])
        at = next((i for i, k in enumerate(kept) if k and (t in k or k in t)), None)
        if at is None:
            best = max(range(len(kept)), key=lambda i: difflib.SequenceMatcher(None, kept[i], t).ratio(), default=None)
            at = best if best is not None and difflib.SequenceMatcher(None, kept[best], t).ratio() > 0.8 else None
        if at is None:
            miss.append("%s [%s] %s" % (w["ID"], w["Label"], str(w["Text"])[:110]))
        else:
            used.add(at)
    extra = [k[:110] for i, k in enumerate(kept) if i not in used]
    n = len(want)
    r.check("%s: at least %s found" % (name, "three in four" if scan else "nine in ten"), n and len(miss) <= n * (0.25 if scan else 0.1), "%d of %d found" % (n - len(miss), n), "Shred answer key",
            "Shred answer key")
    r.note("%s: not found (%d)" % (name, len(miss)), "\n".join(miss))
    r.note("%s: kept, not in the key (%d)" % (name, len(extra)), "\n".join(extra))


@scenario("S08", "Scanned and picture-only documents", 1500, slow=True)
def s08(r):
    ui = r.ui
    with r.step("The scan and the Word file of pictures come in", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + "Attachment J-8 Security Requirements (scanned).pdf"),
                          r.f("Word file that is only scanned pictures.docx")], "Customer Doc")
        r.note("Documents", r.read())
    with r.step("Shred has the scan's words"):
        open_in_shred(ui, "Attachment J-8 Security Requirements (scanned).pdf")
        ui.settle()
        got = r.read()
        r.check("Pieces were read from the scan", left(ui) > 3, got, "the scan's requirements to mark", "Text in images")
        r.note("Shred on the scan", got)
    with r.step("Shred has the words of the Word file of pictures, or says it has none"):
        open_in_shred(ui, "Word file that is only scanned pictures.docx")
        ui.settle()
        r.note("Shred on the Word file of pictures", r.read())


@scenario("S15", "What we hand in, from the customer's words", 900)
def s15(r):
    ui = r.ui
    with r.step("Section L, Sections A to K and the CDRL list are in", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L), r.f(RFP + "NOIA-26-R-0042 Solicitation Sections A to K.pdf"), r.f(RFP + "Attachment J-3 CDRL.xlsx")],
                      "Customer Doc")
        shred(ui, L)
    with r.step("Deliverables lists the five volumes and offers the rest", must=True):
        page(ui, "Deliverables")
        if ui.has("The customer names", kind="button"):
            ui.click("The customer names", part=True, kind="button")
            ui.settle()
        got = r.read()
        r.note("Deliverables", got)
        for v in ("Technical", "Management", "Past Performance", "Price", "Contract Documentation"):
            r.check("Volume listed: " + v, v in got, got, v, "Deliverables key")
        r.check("Reports owed after award are not listed as ours to submit", "A001" not in got and "Monthly Status" not in got, got,
                "CDRLs left out", "Deliverables key")


@scenario("S16", "The calendar from the documents", 900)
def s16(r):
    ui = r.ui
    with r.step("Section L's due date", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
        page(ui, "Schedule")
        got = r.read()
        r.check("Due Jan 15, 2027", "Jan 15" in got, got, "2027-01-15 14:00 ET", "Key dates key")
        r.note("Questions were due Dec 4, 2026 (Section L.10): is that date offered on the calendar?", got)
    with r.step("The amended Section L moves it"):
        page(ui, "Documents")
        ui.click("Add Documents...")
        ui.pick_files(r.f("Section L Instructions to Offerors (Amendment 0001).docx"))
        ui.wait_for("Add 1 Document", 60)
        set_all(ui, "Customer Doc")
        ui.settle()
        new_versions(ui, "Section L Instructions to Offerors")
        versions_added(r, 1)
        page(ui, "Schedule")
        got = r.read()
        r.check("Due Jan 22 now", "Jan 22" in got, got, "2027-01-22 14:00 ET", "Key dates key")
        r.check("Jan 15 is no longer shown as due", "Jan 15" not in got, got, "one due date", "Key dates key")


@scenario("S30", "Setup before any shred", 600)
def s30(r):
    ui = r.ui
    with r.step("Type the sections on Setup with nothing else in the effort", must=True):
        new_effort(r, "C2RS")
        page(ui, "Setup")
        ui.type("1 Technical Approach\n1.1 Understanding\n2 Management Approach", "1 Technical Approach")
        ui.click("Use these sections")
        ui.settle()
        r.shows("Understanding", "The sections are there")
        r.note("Setup", r.read())
    with r.step("Section L comes in later and the typed sections stay"):
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
        shred(ui, L, limit=2)
        page(ui, "Setup")
        ui.settle()
        got = r.read()
        r.check("The typed section is still there", "Understanding" in got, got, "1.1 Understanding")


@scenario("S33", "The customer's answers", 600)
def s33(r):
    ui = r.ui
    with r.step("The answers come in", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f("Government Responses to Questions Round 1.xlsx")], "Customer Doc")
    with r.step("Answers offers them for review"):
        page(ui, "Customer Q&A")
        ui.click("Read the Answers")
        ui.settle()
        ui.click("Answers", part=True, kind="button")
        ui.settle()
        got = r.read()
        r.note("Answers", got)
        r.check("There is something to review", "Nothing to review" not in got, got, "the answers, one by one", "Version changes key")
    with r.step("The same answers as a PDF are the same content"):
        add_documents(r, [r.f("Government Responses to Questions Round 1.pdf")], "Customer Doc")
        page(ui, "Customer Q&A")
        ui.click("Answers", part=True, kind="button")
        r.note("Answers with both formats", r.read())


@scenario("S35", "The same document twice", 600)
def s35(r):
    ui = r.ui
    with r.step("J-1 and its renamed copy", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + SOW)], "Customer Doc")
        page(ui, "Documents")
        ui.click("Add Documents...")
        ui.pick_files(r.f("Attachment J-1 Statement of Work - copy renamed.docx"))
        ui.wait_for("Already Here", 90)
        r.shows("Already Here: Attachment J-1 Statement of Work", "It says the same document is here, before adding")
        ui.click("Cancel", kind="button")
        ui.settle()
        r.same("J-1 is listed once", sum("Attachment J-1" in x for x in rows(ui)), 1)
        late = [f for f in ui.freezes if f["step"]]
        r.check("No freeze", not late, late, "none over 5 seconds")
