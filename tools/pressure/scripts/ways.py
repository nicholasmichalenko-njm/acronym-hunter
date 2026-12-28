"""How proposal work really goes: W1 to W6, W8, W9, W11 and the combined test (stationkeeper-ways-of-working.md).
W7 (someone new to the app is only told "do the technical edit") and the reading halves of W9 and W10 are for whoever
does the workflow review with hands.py: a script cannot say whether a person would understand."""
import os
import re

import drafts_made as DM
from blocks import add_documents, copy_review, decide, every_row, new_effort, new_versions, page, rows, to_row
from drive import StepFailed, plain
from run import scenario
from scripts.acronyms import draft, on_list, terms
from scripts.drafts import with_section_l

VOL = "03 Proposal drafts/Volume I Technical/A2614 Vol I Technical - "


def next_draft(r, path, looks="A2614 Vol I Technical - Author"):
    """The newer file comes in as the next draft of the one here, and Acronyms reads it."""
    ui = r.ui
    n = r.kept.get("draft", 1) + 1
    add_documents(r, [path], more=lambda u: new_versions(u, looks))
    if ui.has("New versions"):
        ui.click("Done")
    r.keep(draft=n)
    page(ui, "Decide")
    if ui.has("Check it"):
        ui.click("Check it")
    ui.wait_for("Draft %d of" % n, 240)
    ui.settle()


def first_terms(ui, n):
    skip = {"New", "Unit", "Acro", "Abb"}
    got = [t for t in rows(ui) if 1 < len(t) < 12 and not t.isdigit() and t not in skip]
    return got[:n]


def read_draft_1(r):
    with_section_l(r)
    draft(r, VOL + "Author draft.docx")
    page(r.ui, "Decide")
    r.ui.click("Check it")
    r.ui.wait_for("read today", 240)
    r.ui.settle()


@scenario("W1", "Start on a loose file, join an effort later", 900)
def w1(r):
    ui = r.ui
    done = []
    with r.step("A draft with nothing open, and its finds", must=True):
        ui.click("Choose a file...")
        ui.pick_files(r.f(VOL + "Author draft.docx"))
        ui.click("OK")
        ui.wait_for("to decide of", 240)
    with r.step("Decide twenty terms"):
        for t in ("C2RS", "CDR", "CRV", "EPS", "FMEA", "FRR", "GN&C", "GSN", "IMS", "IMU", "KSC", "LEO", "LLO", "MLI", "MOC",
                  "NOIA", "PDR", "RCS", "SRR", "TRR"):
            to_row(ui, t)
            ui.click(t, kind="row")
            if not done:
                r.note("The card on a loose file", r.read())
            ui.type("Test meaning of " + t, "Pick one above or type one; it may stay empty")
            ui.click("Add to effort list", kind="button")
            done.append(t)
    r.keep(done=done)
    with r.step("Save it to a new effort", must=True):
        ui.click("Add to an effort or program")
        ui.click("New effort...", kind="menu")
        ui.settle()
        r.note("What it asks", r.read())
        ui.type("From a loose file", near="Effort name")
        ui.click("Choose...")
        where = os.path.join(r.folder, "Efforts")
        os.makedirs(where, exist_ok=True)
        ui.pick_files(where)
        ui.click("Save", kind="button")
        ui.settle()
    with r.step("Every decision came along"):
        page(ui, "Lists")
        got = on_list(ui)
        for t in done:
            r.check("On the effort's list: " + t, t in got, "missing", t)


@scenario("W3", "A new draft lands in the middle of a pass", 1200)
def w3(r):
    ui = r.ui
    with r.step("Draft 1 is read and some of it decided", must=True):
        read_draft_1(r)
        # the draft's own meanings: a made-up one is rightly asked again beside the one the next draft spells out
        some = {"C2RS": "Cislunar Cargo Resupply Services", "CRV": "Cargo Return Vehicle", "GN&C": "Guidance, Navigation and Control",
                "IMS": "Integrated Master Schedule", "LEO": "Low Earth Orbit", "MOC": "Mission Operations Center",
                "NOIA": "National Orbital Infrastructure Agency"}
        for t, means in some.items():
            to_row(ui, t)
            ui.click(t, kind="row")
            ui.settle()
            if t == "NOIA":                                     # its card first asks: NOIA is part of NOIA-26-R-0042 here
                r.check("The card asks which term it is: " + t, ui.has(t + " is part of "), r.read(), "NOIA is part of NOIA-26-R-0042 here")
            else:
                r.check("The draft's own meaning is offered: " + t, any(plain(x).startswith(plain(means)) and "from the text" in plain(x)
                        for _k, x, _on in ui.screen()), "No meaning yet", means + ", From the text")
            decide(ui, t, means)
    with r.step("Draft 2 comes in with a section and a term that are new", must=True):
        p = os.path.join(r.folder, "A2614 Vol I Technical - Second.docx")
        what = DM.changed(r.f(VOL + "Author draft.docx"), p)
        next_draft(r, p)
        r.note("What was changed in the file", what)
    with r.step("Nothing decided is asked again, and only what is new is new"):
        got = terms(ui)
        for t in some:
            r.check("Not asked again: " + t, t not in got, "back on Decide", "held by the list")
        for t in ("CSD", "QXB"):
            r.check("The new term is asked: " + t, t in got, "missing", t)
        r.note("What Acronyms says of the new draft", r.read())
        back = sorted(set(some) & got)
        if back:
            to_row(ui, back[0])
            ui.click(back[0], kind="row")
            ui.settle()
            r.note("What the card says of a decided term on Decide: " + back[0], r.read())


@scenario("W4", "Take a file out and put it back, three times", 900)
def w4(r):
    ui = r.ui
    with r.step("Draft 1 is read and five terms are decided", must=True):
        read_draft_1(r)
        for t in ("C2RS", "CRV", "GN&C", "LEO", "MOC"):
            decide(ui, t, "Test meaning of " + t)
        r.keep(todo=len(terms(ui)))
    for n in (1, 2, 3):
        with r.step("Delete it and add it again, time %d" % n, must=True):
            page(ui, "Documents")
            ui.click("A2614 Vol I Technical", part=True, kind="row", right=True)
            ui.click("Delete...", kind="menu")
            ui.settle()
            if n == 1:
                r.note("What Delete asks", r.read())
            ui.click("Delete", part=True, kind="button")
            ui.settle()
            r.check("It is off the list", not any("A2614 Vol I" in x for x in rows(ui)), " | ".join(rows(ui))[:500])
            add_documents(r, [r.f(VOL + "Author draft.docx")])
            r.same("Listed once", sum("A2614 Vol I Technical" in x for x in rows(ui)), 1)
    with r.step("The decisions are back and the counts agree"):
        page(ui, "Lists")
        got = on_list(ui)
        for t in ("C2RS", "CRV", "GN&C", "LEO", "MOC"):
            r.check("Still on the list: " + t, t in got, "missing", t)
        page(ui, "Decide")
        ui.settle()
        r.same("The same number is left to decide", len(terms(ui)), r.kept["todo"])
        base = os.path.join(r.folder, "Efforts", "C2RS")
        r.note("Folders in the effort", ", ".join(sorted(x for x in os.listdir(base) if os.path.isdir(os.path.join(base, x)))))


@scenario("W5", "Fifty decisions in a row, a correction every fifth", 1500)
def w5(r):
    ui = r.ui
    with r.step("Draft 1 is read", must=True):
        read_draft_1(r)
    with r.step("Fifty decisions with the card, one after the other", must=True):
        import time
        before, slow, n0 = len(terms(ui)), [], ui.n
        n = none = 0
        while n < 50 and none < 40:
            t = time.time()
            if ui.has("Too", kind="button"):
                ui.click("Too", part=True, kind="button")      # Keep NOIA Too: part of a longer find
            if not ui.has("Add to effort list", kind="button"):
                none += 1                        # a find with no card cannot be decided from here
                ui.click("Next to decide")
                ui.settle()
                continue
            n += 1
            ui.click("This document" if n % 5 == 0 else "Add to effort list", part=False, kind="button")
            slow.append(round(time.time() - t, 1))
        r.same("Decisions made", n, 50)
        r.note("Times Next to decide had to be pressed", none)
        r.note("Clicks for fifty decisions", ui.n - n0)
        r.note("Seconds each, slowest five", sorted(slow)[-5:])
        after = len(terms(ui))
        r.check("Fifty fewer to decide, or more where one decision settles two forms", before - after >= 50, before - after, "50 or more")


@scenario("W6", "Cannot decide yet: ask the author, find it again tomorrow", 900)
def w6a(r):
    ui = r.ui
    with r.step("Draft 1 is read", must=True):
        read_draft_1(r)
    with r.step("Five terms go to the author, five are left out of this effort", must=True):
        for t in ("C2RS", "CRV", "GN&C", "LEO", "MOC"):
            to_row(ui, t)
            ui.click(t, kind="row")
            ui.click("Tag: Author Review", kind="button")
        for t in ("GSN", "IMS", "PDR", "FMEA", "RCS"):
            to_row(ui, t)
            ui.click(t, kind="row")
            ui.click("This effort", kind="button")
        ui.wait_for("Saved", 20)
    with r.step("Close for the day"):
        r.check("It closes with no question", ui.close_window())


@scenario("W6", "Cannot decide yet: ask the author, find it again tomorrow")
def w6b(r):
    ui = r.ui
    with r.step("The five for the author can be found together"):
        page(ui, "Lists")
        ui.settle()
        r.note("Lists on opening", r.read())
        ui.choose("Added to effort list", "Author review")
        ui.settle()
        got = terms(ui)
        for t in ("C2RS", "CRV", "GN&C", "LEO", "MOC"):
            r.check("Found: " + t, t in got, "not shown", t)
    with r.step("The five left out can be found together"):
        ui.choose("Author review", "Not a term")
        ui.settle()
        got = terms(ui)
        for t in ("GSN", "IMS", "PDR", "FMEA", "RCS"):
            r.check("Found: " + t, t in got, "not shown", t)


@scenario("W8", "The edit was done, then the draft changed", 1200)
def w8(r):
    ui = r.ui
    with r.step("Copy Review on draft 1, ten findings answered, the edited copy made", must=True):
        with_section_l(r)
        draft(r, VOL + "Author draft.docx")
        copy_review(r)
        for _ in range(10):
            ui.click("Accept", part=False, kind="button")
        ui.click("Make the edited copy")
        ui.settle()
        r.note("After", r.read())
    with r.step("The author's next draft has ten passages reworked and a new section", must=True):
        src = next((p for p in [r.made(".docx")] if p and "edited" in p), r.f(VOL + "Author draft.docx"))
        p = os.path.join(r.folder, "A2614 Vol I Technical - Second.docx")
        r.note("What was changed in the file", DM.changed(src, p))
        add_documents(r, [p], more=lambda u: new_versions(u, "A2614 Vol I Technical - Author"))
        if ui.has("New versions"):
            r.note("What the app says of the new draft", r.read())
            ui.click("Done")
    with r.step("The app says which checks that reopens"):
        page(ui, "Overview")
        r.note("The board", r.read())
        page(ui, "Copy Review")
        ui.settle()
        r.note("Copy Review on the new draft", r.read())


@scenario("W9", "Pick up where I left off", 900)
def w9a(r):
    ui = r.ui
    with r.step("Half of the acronyms decided, then the copy edit begun", must=True):
        read_draft_1(r)
        for t in ("C2RS", "CRV", "LEO"):
            decide(ui, t, "Test meaning of " + t)
        copy_review(r)
        for _ in range(3):
            ui.click("Accept", part=False, kind="button")
        ui.wait_for("Saved", 20)
    ui.close_window()


@scenario("W9", "Pick up where I left off")
def w9b(r):
    ui = r.ui
    with r.step("The board says what is half done, for each tool"):
        r.note("On opening", r.read())
        got = r.read()
        for w in ("Acronyms", "Technical Edit", "Continue"):
            r.check("The board names " + w, w in got, got, w)
    with r.step("Continue on Technical Edit opens it where it stopped"):
        ui.click("Open" if ui.has("You stopped here") else "Continue", near="\u25b8 Technical Edit", kind="button")
        ui.settle()
        r.shows("A2614 Vol I", "It opens the draft that was being edited", wait=3)
    with r.step("The three answers are still there"):
        now = next((t for k, t, _on in ui.screen() if k == "chooser" and "Section L" in t), None)
        if now:
            ui.choose(now, "A2614 Vol I", part=True)
            ui.settle()
        r.shows("3 accepted", "The three answers are still there")


@scenario("W11", "A volume a page over its limit", 900)
def w11(r):
    ui = r.ui
    with r.step("Section L and a draft that is too long", must=True):
        with_section_l(r)
        p = os.path.join(r.folder, "A2614 Vol I Technical - Long.docx")
        DM.longer(r.f(VOL + "Author draft.docx"), p, 4)
        add_documents(r, [p], "Deliverable Draft", more=lambda u: u.choose("Pick a volume", "Volume I:", part=True))
    with r.step("The count against the limit is in view with no check run"):
        page(ui, "Overview")
        got = r.read()
        r.check("Overview shows pages against the limit", re.search(r"(of|/) ?40\b(?! ?(terms|pieces))|\b40 pages?", got) is not None, got, "pages of 40")
        page(ui, "Drafts")
        r.note("Drafts", r.read())
    with r.step("The Page-limited rules say what may be done"):
        page(ui, "Rules")
        ui.click("Page-limited", part=True, kind="tab")
        ui.settle()
        r.note("Page-limited rules", r.read())
