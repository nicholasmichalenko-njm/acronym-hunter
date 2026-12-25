"""Acronyms: S09 to S12, S24 and what came after 4.68.0 (Decide, Lists, First use, a loose file, Suggest Meanings)."""
import os

from blocks import add_documents, decide, every_row, new_effort, page, rows, scan
from drive import StepFailed
from run import scenario

VOL = "03 Proposal drafts/Volume I Technical/A2614 Vol I Technical - "
RFP = "01 Customer documents/RFP/"


def terms(ui):
    """The terms on the list now open, each row's first cell with words that is not a count."""
    first = next((x for x in rows(ui) if len(x) > 1), None)
    if first:
        ui.wheel(-400, first)                    # the list can open part way down
        first = next((x for x in rows(ui) if len(x) > 1), None)
    return set(every_row(ui, first)) if first else set()


def on_list(ui):
    """Every term on Lists. What is already decided sits in a group that opens closed, under what is new."""
    got = terms(ui)
    group = next((x for x in rows(ui) if x.startswith("In the list (")), None)
    if group:
        ui.click(group, kind="row")
        ui.settle()
        got |= terms(ui)
    return got


def draft(r, name, volume="Volume I"):
    def pick(ui):
        ui.choose("Pick a volume", volume, part=True)
    add_documents(r, [r.f(name)], "Deliverable Draft", more=pick)


@scenario("S09", "Customer glossary, meanings in conflict", 900)
def s09(r):
    ui = r.ui
    with r.step("The glossary, the SOW and the TRD come in", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + "Attachment J-4 Glossary of Acronyms.docx"), r.f(RFP + "Attachment J-1 Statement of Work.docx"),
                          r.f(RFP + "Attachment J-2 Technical Requirements Document.pdf")], "Customer Doc")
    with r.step("Acronyms offers the customer's own list", must=True):
        page(ui, "Decide")
        r.shows("Attachment J-4", "It names the glossary it saw")
        r.note("What Acronyms offers", r.read())
        ui.click("Use it as the customer's list")
        r.shows("1 of 1 in use", "The customer's list is in use")
    with r.step("Read the SOW and the TRD", must=True):
        scan(r, "Attachment J-1 Statement of Work", "Attachment J-2 Technical Requirements Document")
        got = terms(ui)
        r.note("Terms to decide", len(got))
    with r.step("The customer's meaning is offered for each term of theirs"):
        for k in r.key("Acronyms key", Effort="Effort A"):
            t = str(k["Term"])
            try:
                if t in got:
                    ui.click(t, kind="row", seconds=1) if t in rows(ui) else decide_row(ui, t)
                    r.check("Meaning of " + t, str(k["Definition given"]) in r.read(), r.read()[-600:], k["Definition given"], "Acronyms key")
                else:
                    r.check("Found: " + t, False, "not on Decide", "found, or already held by the customer's list", "Acronyms key")
            except StepFailed as e:
                r.check("Meaning of " + t, False, e, k["Definition given"], "Acronyms key")


def decide_row(ui, t):
    from blocks import to_row
    to_row(ui, t)
    ui.click(t, kind="row")


@scenario("S10", "Acronyms across three gates of Volume I", 1200)
def s10(r):
    ui = r.ui
    with r.step("The effort has Section L, so its volumes exist", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + "Section L Instructions to Offerors.docx")], "Customer Doc")
        page(ui, "Shred")
        ui.choose("Pick a document to shred", "Section L", part=True)
        ui.wait_for("Not Marked Yet", 120)
    key = r.key("Draft acronyms key")
    before = set()
    for gate, col in (("Author draft", "Author draft"), ("Red team", "Red team"), ("Gold team", "Gold team / Final")):
        with r.step("Volume I, " + gate, must=True):
            if not before:
                draft(r, VOL + gate + ".docx")
            else:
                page(ui, "Documents")
                ui.click("Add Documents...")
                ui.pick_files(r.f(VOL + gate + ".docx"))
                ui.wait_for("Add 1 Document", 60)
                r.note("What the window offers", r.read())
                was = next(t for k, t, _o in ui.screen() if k == "chooser" and "ocument (looks like" in t or k == "chooser" and "ersion of" in t)
                if "looks like" in was:
                    ui.choose(was, "Version of A2614", part=True)
                ui.click("Add 1 Document", part=True)
                if ui.has("Done", part=False):
                    ui.click("Done")
            page(ui, "Decide")
            if ui.has("Check it"):
                ui.click("Check it")
            gate_n = ["Author draft", "Red team", "Gold team"].index(gate) + 1
            ui.wait_for("Draft %d of L.5 Volume I: Technical read" % gate_n, 240)
            got = terms(ui)
            r.note("Terms to decide at " + gate, len(got))
            r.note("New at this gate", ", ".join(sorted(got - before))[:800])
            for k in key:
                if k[col] == "Yes" and "not in" not in str(k["Situation"]) and "never used" not in str(k["Situation"]):
                    r.check("%s: %s is among the finds" % (gate, k["Term"]), any(t.strip() in got for t in str(k["Term"]).split("/")) or str(k["Term"]) in got, "missing", k["Situation"], "Draft acronyms key")
            before |= got


@scenario("S11", "First use on Volume I", 900)
def s11(r):
    ui = r.ui
    want = {"C2RS": "Cislunar Cargo Resupply Services", "GN&C": "Guidance, Navigation, and Control", "LEO": "low Earth orbit",
            "TRL": "Technology Readiness Level", "RCS": "Reaction Control System"}
    with r.step("Section L and the Author draft are in, and the draft is read", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + "Section L Instructions to Offerors.docx")], "Customer Doc")
        page(ui, "Shred")
        ui.choose("Pick a document to shred", "Section L", part=True)
        ui.wait_for("Not Marked Yet", 120)
        draft(r, VOL + "Author draft.docx")
        page(ui, "Decide")
        ui.click("Check it")
        ui.wait_for("read today", 240)
    for t, meaning in want.items():
        with r.step("Add %s to the effort's list" % t):
            decide(ui, t, meaning)
    with r.step("First use tells what is wrong with each"):
        page(ui, "First use")
        ui.settle()
        got = r.read()
        r.note("First use says", got)
        r.note("Its rows", " | ".join(rows(ui))[:1900])
        for t, words in (("C2RS", "used before it is defined"), ("GN&C", "defined twice"), ("TRL", "never defined")):
            r.check("A finding on " + t, t in " ".join(rows(ui)), " | ".join(rows(ui))[:900], words, "Draft acronyms key")
        r.check("No finding on RCS (its first use is in a table)", "RCS" not in rows(ui), "", "", "Draft acronyms key")


@scenario("S12", "One loose file with no effort open", 600)
def s12(r):
    ui = r.ui
    with r.step("Open a file with nothing open", must=True):
        ui.click("Choose a file...")
        ui.pick_files(r.f("Acronym edge cases.docx"))
        r.shows("nothing is kept unless you add it", "It says nothing is kept")
        ui.click("Acronyms", near="OK") if ui.has("Acronyms", part=False, kind="radio") else None
        ui.click("OK")
        ui.wait_for("to decide of", 120)
    with r.step("The hard cases are read right"):
        got = terms(ui)
        for k in r.key("Acronym edge cases key", File="Acronym edge cases.docx"):
            t, yes = str(k["Term"]), str(k["Is it a term?"]).lower().startswith("yes")
            r.check("%s %s a term" % (t, "is" if yes else "is not"), any(x.strip() in got for x in [t] + (t.split(" / ") if yes else [])) == yes,
                    "found" if t in got else "not found",
                    "%s (%s)" % ("found" if yes else "left out", k["Why it is hard"]), "Acronym edge cases key")
        r.note("Everything it lists", ", ".join(sorted(x for x in got if len(x) < 30))[:1900])
    with r.step("Closing it asks what to do with the finds"):
        ui.click("Add to an effort or program")
        r.note("What it asks", r.read())
