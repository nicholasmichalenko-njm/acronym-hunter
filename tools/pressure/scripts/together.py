"""W2, W10 and the combined test: the ways of working met in one effort (stationkeeper-ways-of-working.md)."""
import os

import drafts_made as DM
from blocks import add_documents, decide, new_effort, new_versions, page, rows, shred, to_row
from drive import StepFailed
from run import scenario
from scripts.acronyms import on_list, terms
from scripts.customer import L, RFP
from scripts.ways import VOL, next_draft, read_draft_1


@scenario("W2", "Handed work already under way: two volumes of five are mine", 900)
def w2(r):
    ui = r.ui
    with r.step("The customer's Section L, their outline and their template come in", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
        shred(ui, L)
        page(ui, "Setup")
        ui.click("Bring in an outline...")
        ui.pick_files(r.f("C2RS Outline (team outline workbook).xlsx"))
        ui.settle()
        r.note("Their outline", r.read())
        if ui.has("Use this structure", kind="button"):
            ui.click("Use this structure", kind="button")
            ui.settle()
        r.note("After it is used", r.read())
    with r.step("Two drafts are filed under two volumes"):
        for name, vol in ((VOL + "Red team.docx", "Volume I:"), ("A2614 Vol II Management - Red team.docx", "Volume II:")):
            def pick(ui, vol=vol):
                there = ui.has("Pick a volume", kind="chooser")
                r.check("The draft can be filed under " + vol, there, r.read(), "a list of the five volumes")
                if there:
                    ui.choose("Pick a volume", vol, part=True)
            add_documents(r, [r.f(name)], "Deliverable Draft", more=pick)
    with r.step("Nothing says the other three are late or missing"):
        page(ui, "Overview")
        got = r.read()
        r.note("The board", got)
        r.check("No volume of the other three is called late or missing", not any(w in got.lower() for w in ("overdue", "missing", "late:")),
                got, "no 'missing' or 'overdue'")
        for p in ("Drafts", "Submission Check", "Copy Review", "Decide"):
            page(ui, p)
            r.note(p, r.read())


@scenario("W10", "A deliberate choice undone by someone who did not know", 900)
def w10(r):
    ui = r.ui
    with r.step("A first use find is accepted on purpose", must=True):
        read_draft_1(r)
        for t in ("C2RS", "CRV", "LEO"):
            decide(ui, t, "Test meaning of " + t)
        page(ui, "First use")
        ui.settle()
        r.note("First use before", r.read())
        ui.click("Deny", kind="button")
        ui.settle()
        r.note("Is there a place to say why?", r.read())
    with r.step("The next draft rewords that passage"):
        p = os.path.join(r.folder, "A2614 Vol I Technical - Second.docx")
        r.note("What was changed in the file", DM.changed(r.f(VOL + "Author draft.docx"), p, 10))
        next_draft(r, p)
        page(ui, "First use")
        ui.settle()
        r.note("First use after: does it say the choice was settled?", r.read())


def listed(ui, t):
    """Look once more: the list was filled again by the draft's own note while it was being read down."""
    try:
        to_row(ui, t)
        return True
    except StepFailed:
        return False


@scenario("C1", "The combined test: the ways of working in one effort", 1800, slow=True)
def c1a(r):
    ui = r.ui
    with r.step("W1: a loose draft, ten terms decided, then a new effort", must=True):
        ui.click("Choose a file...")
        ui.pick_files(r.f(VOL + "Author draft.docx"))
        ui.click("OK")
        ui.wait_for("to decide of", 240)
        ui.settle()                                            # the progress line leaves, and the list moves up under the pointer
        done = ["C2RS", "CDR", "CRV", "EPS", "FMEA", "FRR", "GSN", "IMS", "KSC", "LEO"]
        for t in done:
            to_row(ui, t)
            ui.click(t, kind="row")
            ui.click("Add to effort list", kind="button")
        r.keep(done=done)
        ui.click("Add to an effort or program")
        ui.click("New effort...", kind="menu")
        ui.settle()
        ui.type("C2RS", near="Effort name")
        ui.choose("Customer document", "One of our drafts")    # the window offers Customer document first
        ui.click("Choose...")
        where = os.path.join(r.folder, "Efforts")
        os.makedirs(where, exist_ok=True)
        ui.pick_files(where)
        ui.click("Save", kind="button")
        ui.wait_for("Add 1 Document", 60)                      # a draft goes through Add Documents, as any other
        ui.click("Add 1 Document", kind="button")
        ui.wait_for("Add 1 Document", 120, gone=True)
        ui.settle()
    with r.step("W2: the customer's Section L comes later", must=True):
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
    with r.step("W5 and W6: one misread, one for the author"):
        page(ui, "Decide")
        ui.settle()
        for t, b in (("PDR", "This effort"), ("MOC", "Tag: Author Review")):
            to_row(ui, t)
            ui.click(t, kind="row")
            ui.click(b, kind="button")
        ui.settle()
        r.keep(todo=len(terms(ui)))
    with r.step("W9: close halfway"):
        r.check("It closes with no question", ui.close_window())


@scenario("C1", "The combined test: the ways of working in one effort")
def c1b(r):
    ui = r.ui
    with r.step("W9: what is done and left can be said from the first screen", must=True):
        r.note("On opening", r.read())
        page(ui, "Lists")
        got = on_list(ui)
        for t in r.kept["done"]:
            r.check("Kept: " + t, t in got, "missing", t)
    with r.step("W3, W8, W11: a longer draft with new words arrives", must=True):
        a, b = os.path.join(r.folder, "one.docx"), os.path.join(r.folder, "A2614 Vol I Technical - Second.docx")
        r.note("Changed in the file", DM.changed(r.f(VOL + "Author draft.docx"), a))
        DM.longer(a, b, 4)
        add_documents(r, [b], more=lambda u: new_versions(u, "A2614 Vol I Technical - Author draft") if u.has(
            "looks like A2614") else None)
        if ui.has("New versions"):
            r.note("What the app says of the new draft", r.read())
            ui.click("Done")
        page(ui, "Decide")
        if ui.has("Check it"):
            ui.click("Check it")
            ui.wait_for("to decide", 240)
            ui.settle()
        got = terms(ui)
        for t in r.kept["done"] + ["PDR", "MOC"]:
            r.check("Not asked again: " + t, t not in got, "back on Decide", "held")
        for t in ("CSD", "QXB"):
            r.check("The new term is asked: " + t, t in got or listed(ui, t), "missing", t)
    with r.step("W4: the draft is deleted and added back"):
        page(ui, "Documents")
        ui.click("A2614 Vol I Technical", part=True, kind="row", right=True)
        ui.click("Delete...", kind="menu")
        ui.settle()
        ui.click("Delete", part=True, kind="button")
        ui.settle()
        add_documents(r, [b])
        page(ui, "Lists")
        got = on_list(ui)
        for t in r.kept["done"]:
            r.check("Still on the list: " + t, t in got, "missing", t)
    with r.step("The board tells the state of every tool"):
        page(ui, "Overview")
        r.note("The board", r.read())
