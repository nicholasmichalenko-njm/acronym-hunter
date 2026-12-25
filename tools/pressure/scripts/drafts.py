"""Our own drafts: checks, editing, facts, markups, redlines, graphics and the submission. S13 to S17, S31, S32, S36."""
import os

from blocks import add_documents, new_effort, page, rows, shred
from drive import StepFailed
from run import scenario

RFP = "01 Customer documents/RFP/"
L = "Section L Instructions to Offerors.docx"
VOL = "03 Proposal drafts/Volume I Technical/A2614 Vol I Technical - "


def with_section_l(r, marked=False):
    new_effort(r, "C2RS")
    add_documents(r, [r.f(RFP + L)], "Customer Doc")
    page(r.ui, "Shred")
    if marked:
        shred(r.ui, L)
    else:
        r.ui.choose("Pick a document to shred", "Section L", part=True)
        r.ui.wait_for("Not Marked Yet", 120)


def draft(r, path, volume="Volume I:"):
    add_documents(r, [r.f(path)], "Deliverable Draft", more=lambda ui: ui.choose("Pick a volume", volume, part=True))


@scenario("S13", "A marked-up PDF back into Word", 600)
def s13(r):
    ui = r.ui
    with r.step("The effort and the author's Word file", must=True):
        with_section_l(r)
        draft(r, VOL + "Author draft.docx")
    with r.step("Put the reviewer's PDF comments into the Word file"):
        ui.click("Drafts", kind="button")
        ui.click("Reviewer markups", kind="tab")
        ui.click("Put a PDF's comments into my Word file...")
        ui.settle()
        r.note("What it asks first", r.read())
        ui.pick_files(r.f("Red team comments (Acrobat).pdf"))
        ui.settle()
        r.note("Then", r.read())


@scenario("S14", "Redlining: the model contract", 600)
def s14(r):
    ui = r.ui
    with r.step("J-7 comes in as a Redline", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + "Attachment J-7 Model Contract Clauses.docx")], "Redline")
    with r.step("Redlining lists it"):
        page(ui, "Redlining")
        r.shows("Attachment J-7", "J-7 is on the list")
        r.note("The page", r.read())
    with r.step("Prepare says the customer already used red and struck text"):
        ui.click("Prepare", part=True, kind="button")
        ui.settle()
        got = r.read()
        r.note("After Prepare", got)
        r.check("It names the customer's own red", "already" in got or "clause" in got.lower(), got, "clauses 2 and 5 already carry red and struck text", "Redline key")


@scenario("S17", "Submission Check on the Gold draft and the final PDF", 900)
def s17(r):
    ui = r.ui
    with r.step("Section L is marked and the Gold draft is in", must=True):
        with_section_l(r, marked=True)
        draft(r, VOL + "Gold team.docx")
    with r.step("Submission Check takes the newest draft"):
        page(ui, "Submission Check")
        r.note("The page", r.read())
        if ui.has("Add volumes..."):
            ui.click("Add volumes...")
            r.note("What Add volumes offers", r.read())
            ui.click("A2614 Vol I Technical", part=True)
            ui.click("Add", kind="button")
        ui.click("Check", part=True, kind="button")
        ui.settle()
        got = r.read()
        r.note("What it found", got)
        r.note("Its rows", " | ".join(rows(ui))[:1900])


@scenario("S31", "Graphics Review: three versions and the wrong file types", 900)
def s31(r):
    ui = r.ui
    with r.step("Start an effort", must=True):
        new_effort(r, "C2RS")
        page(ui, "Graphics Review")
    with r.step("Upload the first version of the ConOps", must=True):
        ui.click("Upload")
        ui.pick_files(r.f("Graphic review/A2614_Fig_C2RS-ConOps_v1.png"))
        ui.wait_for("ConOps", 60)
        r.note("The page", r.read())
    with r.step("Draw a box, say what is wrong, decide"):
        ui.click("Box", part=False, kind="button")
        ui.drag(620, 380, 760, 460)
        ui.settle()
        r.note("After drawing", r.read())
        ui.type("Text is too small", "Reply")
        ui.click("Post", kind="button")
        ui.click("Not Approved, Changes Required")
        ui.settle()
        r.note("After the decision", r.read())
    with r.step("The picture check finds the small text"):
        ui.click("Check Picture")
        ui.settle()
        got = r.read()
        r.note("Check Picture says", got)
        r.check("It says lines are too small when printed", "too small" in got, got, "v1 text is about 6 pt, below 8 pt", "Text in images")


@scenario("S36", "Copy Review on Volume I", 600)
def s36(r):
    ui = r.ui
    with r.step("The Author draft is in", must=True):
        with_section_l(r)
        draft(r, VOL + "Author draft.docx")
    with r.step("Review it"):
        page(ui, "Copy Review")
        r.check("The draft is offered, and no customer document", "A2614" in r.read() and "Section L" not in r.read(), r.read())
        ui.click("Review", part=False, kind="button")
        ui.settle()
        ui.wait_for("Not reviewed yet", 120, gone=True)
        r.note("What it found", r.read())
        got = " | ".join(rows(ui))
        r.note("The findings", got[:1900])
    with r.step("Accept one, skip one, and make the edited copy"):
        for b in ("Accept", "Skip here"):
            ui.click(b, part=False, kind="button")
        ui.click("Make the edited copy")
        ui.settle()
        r.note("After", r.read())
        r.check("An edited copy is there", "edited" in (r.made(".docx") or ""), r.made(".docx"))
