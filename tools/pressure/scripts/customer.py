"""From the customer's documents to the setup: S01, S03, S04, S07, S16, S25, S30, S33 and the first flows."""
import os

from blocks import add_documents, left, new_effort, new_versions, page, rows, set_all, shred, versions_added
from run import scenario

L = "Section L Instructions to Offerors.docx"
SOW = "Attachment J-1 Statement of Work.docx"
RFP = "01 Customer documents/RFP/"


@scenario("F1", "Flow: start an effort and add the whole RFP", 900)
def f1(r):
    ui = r.ui
    with r.step("Start an effort in its own folder", must=True):
        new_effort(r, "C2RS")
    with r.step("Add every file of the RFP folder as Customer Doc", must=True):
        files = r.folder_files("Effort A - C2RS Full RFP/01 Customer documents/RFP")
        add_documents(r, files, "Customer Doc")
        r.note("Actions so far (the flows page had 9 with the folder picked, 13 without)", ui.n)
    with r.step("Every file is listed once, as Customer Doc"):
        page(ui, "Documents")
        got = rows(ui)
        for f in files:
            stem = os.path.splitext(os.path.basename(f))[0]
            named = [x for x in got if x == stem or x.startswith(stem + " (")]      # a kind can stand behind the name
            others = [os.path.splitext(os.path.basename(z))[0] for z in files if z != f]
            r.same("Listed once: " + stem, len([x for x in named if not any(x.startswith(o) for o in others if len(o) > len(stem))]), 1, "Files")
        r.same("Typed Customer Doc", sum(x == "Customer Doc" for x in got), len(files))
    with r.step("Overview says what comes next"):
        page(ui, "Overview")
        r.shows("Shred")
        r.note("The board after adding", r.read())


@scenario("S01", "The whole effort in order, customer documents to the setup", 1500)
def s01(r):
    ui = r.ui
    with r.step("Start the effort and add Sections L and M and the SOW", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L), r.f(RFP + "Section M Evaluation Factors.pdf"), r.f(RFP + SOW)], "Customer Doc")
    with r.step("Mark Section L by taking each suggestion"):
        n0 = ui.n
        r.note("Suggestions taken, marked Not a Requirement, actions", "%d, %d, %d" % (*shred(ui, L), ui.n - n0))
        r.same("Nothing left to mark in Section L", left(ui), 0, "Shred answer key")
    with r.step("Mark Section M"):
        r.note("Suggestions taken in Section M", shred(ui, "Section M Evaluation Factors.pdf"))
        r.same("Nothing left to mark in Section M", left(ui), 0, "Shred answer key")
    with r.step("The outline takes the customer's volumes"):
        page(ui, "Outline")
        got = " | ".join(rows(ui) + [t for k, t, _o in ui.screen() if k == "tab"])
        for v in ("Volume I: Technical", "Volume II: Management", "Volume III: Past Performance", "Volume IV: Price",
                  "Volume V: Contract Documentation"):
            r.check("In the outline: " + v, v in got, got, v, "Outline key")
        for no in ("L.1 General Instructions", "L.2 Proposal Submission", "L.4 Page Format"):
            r.check("Not a section of ours: " + no, no not in got, "it is a section of the response", "left out: it says how to submit")
    with r.step("The matrix goes out to Excel"):
        page(ui, "Matrix")
        ui.click("Export to Excel...")
        ui.pick_files(os.path.join(r.folder, "matrix.xlsx"))
        r.check("The workbook is there", os.path.isfile(os.path.join(r.folder, "matrix.xlsx")))
    with r.step("Make the setup"):
        page(ui, "Setup")
        ui.click("Make the setup")
        if ui.has("Make anyway"):
            r.note("What Ready to make still asked for", r.read())
            ui.click("Make anyway")
        ui.wait_for("setups made in", 120)
        made = r.made("Volume I Technical.docx") or r.made(".docx")
        r.check("Word files were made", bool(made), made)


@scenario("S03", "Amendment 0001 arrives after the shred", 1500)
def s03(r):
    ui = r.ui
    with r.step("Section L and the SOW are in, and Section L is marked", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L), r.f(RFP + SOW)], "Customer Doc")
        r.keep(marked=shred(ui, L))
        r.keep(open=left(ui))
    with r.step("Add the two amended files as new versions", must=True):
        page(ui, "Documents")
        ui.click("Add Documents...")
        ui.pick_files(r.f("Section L Instructions to Offerors (Amendment 0001).docx"),
                      r.f("Attachment J-1 Statement of Work (Amendment 0001).docx"))
        ui.wait_for("Add 2 Documents", 60)
        set_all(ui, "Customer Doc")
        ui.settle()
        r.note("What the window offers", r.read())
        new_versions(ui, "Section L Instructions to Offerors", "Attachment J-1 Statement of Work")
        versions_added(r, 2)
    with r.step("The overview says there are changes, and opens them"):
        page(ui, "Overview")
        r.shows("Change", "Overview tells of the changes")
        r.note("The board", r.read())
    with r.step("What was marked and did not change is still marked"):
        page(ui, "Shred")
        ui.wait_for("Marked in this document", 180)
        r.note("Shred after the amendment", r.read())
        r.check("Decisions carried forward", left(ui) <= 8, left(ui),
                "at most the 8 changed or new pieces of Section L", "Version changes key")
    with r.step("The due date moved to January 22, 2027"):
        page(ui, "Schedule")
        r.shows("Jan", "The calendar has the date")
        got = r.read()
        r.check("January 22 is the due date", "22" in got and "Jan" in got, got, "2027-01-22 14:00 ET", "Key dates key")


@scenario("S04", "Draft RFP, then the final RFP", 900)
def s04(r):
    ui = r.ui
    with r.step("An effort from the two draft files", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f("Draft RFP Section L.docx"), r.f("Draft RFP Attachment J-1 SOW.docx")], "Customer Doc")
        r.note("Suggestions taken", shred(ui, "RFP Section L"))
    with r.step("The final files come in as new versions"):
        page(ui, "Documents")
        ui.click("Add Documents...")
        ui.pick_files(r.f(RFP + L), r.f(RFP + SOW))
        ui.wait_for("Add 2 Documents", 60)
        set_all(ui, "Customer Doc")
        ui.settle()
        r.check("Offers the match on both", sum("looks like RFP" in t for k, t, _o in ui.screen()) >= 2, r.read(),
                "looks like the draft it replaces, on each row")
        new_versions(ui, "RFP Section L", "RFP Attachment J-1 SOW")
        versions_added(r, 2)
    with r.step("L.11 Oral Presentations is new"):
        page(ui, "Shred")
        ui.wait_for("Marked in this document", 180)
        r.note("Shred on the final Section L", r.read())


@scenario("S25", "Two efforts with a file of the same name", 600)
def s25(r):
    ui = r.ui
    with r.step("The first effort has its J-1, one piece marked", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + SOW)], "Customer Doc")
        shred(ui, SOW, limit=5)
        r.keep(open=left(ui))
    with r.step("A second effort takes a different J-1", must=True):
        ui.click("C2RS \u25be", kind="label")
        ui.click("Start an effort...", kind="menu")
        ui.type("Ground Station", "Effort name")
        ui.click("Choose...")
        ui.pick_files(os.path.join(r.folder, "Efforts"))
        ui.click("Create effort")
        ui.wait_for("The deliverables board", 30)
        add_documents(r, [r.f("Task Order RFQ/01 Customer documents/" + SOW)], "Customer Doc")
        page(ui, "Shred")
        ui.wait_for("Marked in this document", 120)
        r.shows("Marked in this document: nothing yet", "Nothing crossed into the second effort")
