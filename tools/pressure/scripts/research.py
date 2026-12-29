"""W12 to W23: the twelve researched moments he kept (his card, 2026-12-25 13:13 MT, "Keep all twelve"), as written on
stationkeeper-ways-of-working.md. What the app is likely to fail at is checked all the same: a line that differs here is
the gap itself, for the report to call a tool gap or a process gap."""
import datetime
import os
import re
import shutil
import time

import papers_made as PM
from blocks import add_documents, copy_review, decide, every_row, new_versions, page, rows, scan, to_row
from drive import StepFailed
from run import scenario
from scripts.customer import L
from scripts.drafts import VOL, draft, with_section_l

V2 = "A2614 Vol II Management - Red team.docx"
V3 = "A2614 Vol III Past Performance - Gold team.docx"
V5 = "A2614 Vol V Contract Documentation - draft.docx"
FINAL = "_VolI.pdf"
BESIDE = "Stress - 340 page"


def all_words(r, on=None):
    """What the screen says, the list that holds `on` (else the first one) read to its end."""
    first = next((x for x in rows(r.ui) if (x == on if on else len(x) > 1)), None)
    return r.read() + (" | " + " | ".join(every_row(r.ui, first)) if first else "")


def says(r, what, words, want, got=None, key=""):
    """One line: every one of these words is on the screen (or in got)."""
    got = all_words(r) if got is None else got
    r.check(what, all(w.lower() in got.lower() for w in words), got, want, key)
    return got


def start(r, marked=False):
    """The effort with Section L in it. The app's own matrix and its dated copies are never added as documents (4.356.0)."""
    with_section_l(r, marked)
    r.ui.settle()


def after(text, words):
    """What follows the last place these words stand; nothing when they are not there."""
    return text.rpartition(words)[2] if words in text else ""


def beside(ui, words):
    """The cell to the right of this one, read on the screen: every_row gives a repeated word once only."""
    to_row(ui, words)
    now = rows(ui)
    return (now[now.index(words) + 1:] or [""])[0]


def report(r):
    """Submission Check on the newest drafts, its report read to the end."""
    ui = r.ui
    page(ui, "Submission Check")
    ui.click("Check the newest drafts" if ui.has("Check the newest drafts", kind="button") else "Check now", kind="button")
    ui.settle()
    ui.wait_for("Checking the volumes", 300, gone=True)
    ui.settle()
    got = " | ".join(every_row(ui, "The deliverables list"))         # the report alone, not the volumes above it
    for i in range(0, len(got), 3000):
        r.note("The report, part %d" % (i // 3000 + 1), got[i:i + 3000])
    last = next((x for x in reversed(rows(ui)) if len(x) > 1), None)
    if last:
        ui.wheel(-400, last)                     # back to its top, for a click on a line
    return got


def facts(r):
    """The Facts and Numbers tab (4.355.0; the Wall of Truth page set aside before it)."""
    page(r.ui, "Facts and Numbers")
    r.ui.settle()


def check_facts(r, over):
    """Check the drafts, to its end; the line, the pairs and every row of the lists named."""
    ui = r.ui
    ui.click("Check the drafts", kind="button")
    ui.settle()
    ui.wait_for("still being read", 120, gone=True)
    ui.settle()
    got = r.read()
    for on in over:
        ui.wheel(12, "Check the drafts")              # the lists are under the wall, down the page
        if on in rows(ui):
            got += " | " + " | ".join(every_row(ui, on))
    return got


def truth(r, what, value, beside="", never="", kind="Number"):
    """One fact on the Wall of Truth."""
    ui = r.ui
    ui.click("+ Truth...", part=True, kind="button")
    ui.type(what, "What the truth is about")
    if kind != "Number":
        ui.choose("Number", kind)
    ui.type(value, "The value, written the way")
    if beside:
        ui.type(beside, "Words that appear near it")
    if never:
        ui.type(never, "Forms never to use")
    ui.click("OK" if ui.has("OK", part=False, kind="button") else "Save", kind="button")
    ui.settle()


def in_volume(r, path, volume):
    add_documents(r, [path], "Deliverable Draft", more=lambda ui: ui.choose("Pick a volume", volume, part=True))


@scenario("W12", "The last two hours: one file is still wrong when the upload should begin", 600)
def w12(r):
    ui = r.ui
    with r.step("The due time is two hours away, in the customer's time zone", must=True):
        start(r)
        et = datetime.timezone(datetime.timedelta(hours=-5))                       # January and December: Eastern Standard Time
        due = datetime.datetime.now(et) + datetime.timedelta(hours=2, minutes=1)
        said = due.strftime("%b %d, %Y, ") + due.strftime("%I:%M %p").lstrip("0").lower().replace("am", "a.m.").replace("pm", "p.m.") + " ET"
        page(ui, "Customer")
        ui.click("Jan 15, 2027", part=True)
        ui.type(said, "Proposal due", enter=True)
        ui.settle()
        r.note("Due time typed", said)
        r.note("Customer page", r.read())
        page(ui, "Overview")
        got = r.read()
        r.check("About two hours are left", "0 days" in got and ("01:5" in got or "02:00" in got), got, "0 days, 01:59 or so")
        r.check("The due time is said in the customer's zone", said.split(", ")[2].split(" ET")[0] in got, got, said)
    with r.step("The folder to upload: five volumes, one named wrong and one too large", must=True):
        folder = os.path.join(r.folder, "Upload")
        bad = PM.package(r.f(FINAL), folder)
        for v, p in (("Volume I:", VOL + "Gold team.docx"), ("Volume II:", V2), ("Volume III:", V3)):
            draft(r, p, v)
        report(r)
        ui.click("The package folder", kind="row", double=True)
        ui.click("Choose...", kind="button")
        ui.pick_files(folder)
        ui.settle()
        ui.click("Check the package", kind="button")
        ui.wait_for("PDFs checked", 60)
        got = all_words(r)
        r.note("With nothing else typed", got)
        r.check("The file over the limit is named", bad["too large"] in got and "over the 25 MB limit" in got, got, bad["too large"])
        r.check("The file with the wrong name is named, from the customer's rule", "name does not" in got or "file name" in got.split("PDFs checked")[-1].lower(),
                got.split("PDFs checked")[-1], bad["wrong name"] + " breaks the naming rule the page itself quotes")
    with r.step("The same with the solicitation number typed as a word every name must hold"):
        ui.type("NOIA-26-R-0042", "Words every file name must hold", enter=True)
        ui.type("Volume I\nVolume II\nVolume III\nVolume IV\nVolume V", "One a line: each volume and form")
        ui.wheel(-40, "The RFP's Written Rules")                 # the page went down to the boxes; its button is above them
        ui.click("Check the package", kind="button")
        ui.settle()
        got = all_words(r).split("PDFs checked")[-1]
        r.note("What the package check says now", got)
        r.check("The wrong name is said now", "NOIA-26-R-0042" in after(got, bad["wrong name"]), got, "it lacks NOIA-26-R-0042")
        r.check("The wrongly named file still counts as Volume III", "(missing)" not in got, got, "no volume said to be missing: Vol 3 is Volume III")
    with r.step("One screen says what is ready, what is wrong and how long is left"):
        got = report(r)
        says(r, "The report's package line says the faults", ["The package folder", "problem"], "the number of faults and the missing volume", got)
        top = r.read()
        r.check("The time left is on that screen too", any(w in top for w in ("DUE", "Due in", "01:", "hours left", "minutes left")), top, "the time left beside the report")


@scenario("W13", "An amendment is posted late and nobody signs it", 600)
def w13(r):
    ui = r.ui
    with r.step("Section L, two drafts, then Amendment 0001", must=True):
        start(r, marked=True)
        draft(r, VOL + "Gold team.docx")
        draft(r, V5, "Volume V:")
        add_documents(r, [r.f("Amendment 0001 (summary of changes).pdf")], "Customer Doc")
    with r.step("Submission Check raises the acknowledgment"):
        got = report(r)
        line = got.split("Amendments acknowledged")[-1][:140] if "Amendments acknowledged" in got else "no such line"
        r.check("It raises that an amendment must be acknowledged", "acknowledged" in got.lower(), line, "a line on it")
        r.check("It names the amendment", "Amendment 0001" in line, line, "Amendment 0001")
        r.check("It says the signed form is not among our files", "missing" in line.lower() or "not here" in line.lower() or "no file" in line.lower(), line,
                "the signed form is missing from Volume V")
    with r.step("The form is offered as something we hand in"):
        page(ui, "Deliverables")
        if ui.has("The customer names", kind="button"):
            ui.click("The customer names", part=True, kind="button")
            ui.settle()
        says(r, "The signed amendment is on the list or offered", ["Amendment 0001"], "Amendment 0001, signed")
    with r.step("The date the amendment moved is not lost"):
        page(ui, "Overview")
        got = r.read()
        r.check("It says the documents give January 22 now", "Jan 22" in got, got, "Jan 22, 2027", "Key dates key")


@scenario("W14", "Good content in the wrong volume", 900)
def w14(r):
    ui = r.ui
    with r.step("Key personnel is written in Volume III, not in Volume II where it was asked for", must=True):
        start(r, marked=True)
        two, three = (os.path.join(r.folder, n) for n in ("A2614 Vol II Management - Red team.docx", "A2614 Vol III Past Performance - Gold team.docx"))
        r.note("Paragraphs taken out of Volume II", PM.without(r.f(V2), two, "Key Personnel"))
        PM.say(r.f(V3), three, ["We propose Dana Whitfield as Program Manager. The resume follows, and the letter of commitment is signed.",
                                "Resume: Dana Whitfield, Program Manager. " + PM.BODY], heading="Key Personnel")
        in_volume(r, two, "Volume II:")
        in_volume(r, three, "Volume III:")
    with r.step("Submission Check says where it was asked for"):
        got = report(r)
        three_ = after(got, "Vol III Past Performance - Gold team")
        r.check("Volume II is said to lack Key Personnel", "Key Personnel" in after(got, "Vol II Management - Red team").split("Vol III")[0], got,
                "L.6.2 Key Personnel not in the volume")
        r.check("Volume III's lines say Key Personnel belongs in Volume II", "Key Personnel" in three_ and "Volume II:" in three_, three_,
                "Key Personnel is asked for in Volume II (L.6.2)")
    with r.step("Drafts, Status says it too"):
        page(ui, "Drafts")
        ui.click("Read the drafts", kind="button")
        ui.settle()
        ui.wait_for("Not read yet", 120, gone=True)
        r.note("Drafts after reading", all_words(r))


@scenario("W15", "A named key person leaves after the drafts are done", 900)
def w15(r):
    ui = r.ui
    old, new = "Dana Whitfield", "Morgan Ellis"
    with r.step("The name is in the text, a table, a resume and a picture", must=True):
        start(r)
        pic = PM.name_picture(os.path.join(r.folder, "Program office chart.png"), "Program Manager", old)
        p = os.path.join(r.folder, "A2614 Vol II Management - Red team.docx")
        PM.say(r.f(V2), p, ["%s leads the program office. The customer meets %s every week." % (old, old)], heading="Program Office",
               table=[("Role", "Name"), ("Program Manager", old), ("Chief Engineer", "Rita Okafor")], picture=pic)
        in_volume(r, p, "Volume II:")
        add_documents(r, [r.f("Resume - Dana Whitfield (3 pages, limit is 2).docx"), pic])
    with r.step("Documents finds every file with the name, as the app ships"):
        page(ui, "Documents")
        ui.type(old, "Find: names, tags and the text")
        ui.settle()
        ui.wait_for("Reading", 60, gone=True)
        got = " | ".join(rows(ui))
        r.note("Found on Documents", got)
        for f in ("A2614 Vol II Management", "Resume - Dana Whitfield", "Program office chart"):
            r.check("Found: " + f, f in got, got, f)
    with r.step("The name is changed on Facts and Numbers"):
        facts(r)
        r.note("The wall, empty", r.read())
        truth(r, "Program Manager", new, never=old, kind="Name")
        r.note("The wall", r.read())
        got = check_facts(r, ("Volume II", "Program office chart"))
        r.note("What it found", got)
        r.check("The new sentence and the new table's row are listed", "leads the program office" in got and "Program Manager " + old in got, got, "both")
        r.check("The resume is listed", "Resume - Dana" in got, got, "the resume file")
        r.check("The picture is listed", "chart" in got.lower() or "picture" in got.lower() or "figure" in got.lower(), got, "the name in the picture")


@scenario("W16", "Two volumes say different things", 900)
def w16(r):
    ui = r.ui
    with r.step("Volume I says 3 ground station sites and Volume II says 4", must=True):
        start(r)
        one, two = (os.path.join(r.folder, n) for n in ("A2614 Vol I Technical - Red team.docx", "A2614 Vol II Management - Red team.docx"))
        PM.say(r.f(VOL + "Red team.docx"), one, ["The network has 3 ground station sites on two continents."], heading="Ground Network")
        PM.say(r.f(V2), two, ["The network has 4 ground station sites on two continents."], heading="Ground Network")
        in_volume(r, one, "Volume I:")
        in_volume(r, two, "Volume II:")
    with r.step("The app says so with no fact set by anyone"):
        facts(r)
        got = check_facts(r, ())
        r.note("What it says", got)
        r.check("The two counts are shown together", "3 ground station sites" in got and "4 ground station sites" in got, got, "both sentences, side by side")
    with r.step("Use This puts Volume I's 3 on the wall"):
        ui.click("Use This", kind="button")
        ui.settle()
        got = all_words(r, "Volume II")
        r.note("What it found", got)
        r.check("Volume II's 4 is found", "4 ground station sites" in got and "Volume II" in got, got, "4 beside ground station sites, Volume II", "Wall of Truth key")
        r.check("Volume I's 3 is not called wrong", "has 3 ground station sites" not in got, got, "only the wrong one")


@scenario("W17", "Comments from several reviewers, two of them against each other, one late", 900)
def w17(r):
    ui = r.ui
    with r.step("Volume I and its first reviewer's PDF", must=True):
        start(r)
        src = r.f(VOL + "Author draft.docx")
        draft(r, VOL + "Author draft.docx")
        first = r.f("Red team comments (Acrobat).pdf")
        second = os.path.join(r.folder, "A2614 Vol I Author draft - comments two.pdf")
        PM.reviewer_pdf(first, second, [("Rita Okafor", "lowest-risk path", "Keep this sentence. It is our win theme.")])
        late = os.path.join(r.folder, "A2614 Vol I Technical - Author draft (late comments).docx")
        r.note("The late Word comments are on", PM.word_comments(src, late, [(3, "Tom Alvarez", "Too long. Cut to two sentences.")]))
    for n, (copy, who) in enumerate(((first, "Ben Carter"), (second, "Rita Okafor"), (late, "Tom Alvarez")), 1):
        with r.step("Reviewer %d's copy joins the list" % n if n < 3 else "The late Word file with comments joins too", must=True):
            page(ui, "Drafts")
            ui.click("Reviewer Markups", kind="tab")
            ui.click("Add a Reviewed Copy", kind="button")
            ui.pick_files(copy)
            ui.wait_for("from " + who, 240, kind="label")
            ui.settle()
            r.note("After copy %d" % n, r.read())
    with r.step("One list holds every reviewer's comments"):
        got = all_words(r)
        r.check("Every reviewer's comments show together", all(x in got for x in ("Ben Carter", "Rita Okafor", "Tom Alvarez")), got, "one list with all three reviewers' lines")
        r.check("What each reviewer wrote can be read in the list", "It is our win theme" in got and "Cut to two sentences" in got, got, "Keep this sentence. It is our win theme. Too long. Cut to two sentences.")
        ui.click("Same Words", kind="button", part=True)
        got = all_words(r)
        r.check("The two that disagree are shown together", "reviewers on the same words" in got and "Ben Carter" in got and "Rita Okafor" in got, got,
                "take out and keep, on 'We believe this is the lowest-risk path.'")
        r.check("Each can be given a decision", got.count("To Decide") > 2, got, "each says To Decide")
        ui.click("All", kind="button")
    with r.step("Each comment is decided"):
        for _ in range(12):                              # a person at the keyboard: A takes the comment lit, Down goes on
            ui.click("To Decide", kind="button")
            row = next((x for x in rows(ui) if "To Decide" in x), None)
            if row is None:
                break
            ui.click(row, kind="row")
            ui.key("A")
        ui.click("All", kind="button")
        r.check("Nothing is left to decide", ui.has("all decided"), r.read(), "all decided")
        r.check("A comment that lost says whose was taken", "edit accepted instead" in all_words(r), all_words(r), "Rejected: ...'s edit accepted instead")
    with r.step("What was accepted goes into one Word copy"):
        ui.click("Export to Word", kind="button")
        ui.wait_for("Your draft is not changed", 240)
        r.check("One copy, checked against the draft", ui.has("it is your draft, word for word"), r.read(), "word for word")
        r.note("Whose comments the Word files hold", PM.commenters(os.path.join(r.folder, "Efforts", "C2RS")))


@scenario("W18", "Two people edited the same draft, and both files are called the latest", 900)
def w18(r):
    ui = r.ui
    with r.step("Draft 1, then one editor's file as draft 2", must=True):
        start(r)
        src = r.f(VOL + "Author draft.docx")
        draft(r, VOL + "Author draft.docx")
        a, b = (os.path.join(r.folder, "A2614 Vol I Technical - %s.docx" % x) for x in ("latest", "latest (2)"))
        PM.reworded(src, a, {4: "The first editor put in the weekly report.", 9: "The first editor put in the spare crane."})
        PM.reworded(src, b, {6: "The second editor put in the night shift.", 12: "The second editor put in the new hatch seal."})
        add_documents(r, [a], more=lambda u: new_versions(u, "A2614 Vol I Technical - Author"))
        r.note("What it says of the first", r.read())
        if ui.has("New versions"):
            ui.click("Done", kind="button")
    with r.step("The other editor's file comes in, made from draft 1 as well", must=True):
        add_documents(r, [b], more=lambda u: r.note("What it offers", u.has("looks like") and " | ".join(t for k, t, _o in u.screen() if k == "chooser")) or
                      new_versions(u, "A2614 Vol I Technical - Author"))
        got = r.read()
        r.check("It warns that draft 2's changes are not in this file", "first editor" in got.lower() or "not in this" in got.lower() or "made from draft 1" in got.lower(), got,
                "two passages of draft 2 are gone from this one")
        if ui.has("What is missing"):                            # 4.358.0 (ID-1): the window that names them
            ui.click("Close", kind="button")
            ui.settle()
        if ui.has("New versions"):
            ui.click("Done", kind="button")
    with r.step("What each of them changed can be seen"):
        page(ui, "Documents")
        got = all_words(r)
        r.check("Draft 1, 2 and 3 are all still there", all("Draft %d" % n in got for n in (1, 2, 3)), got, "three drafts")
        ui.click("Compare with Draft 3", part=True)
        ui.settle()
        got = all_words(r)
        r.note("Draft 2 beside draft 3", got)
        r.check("The first editor's two sentences are shown as gone from draft 3", "weekly report" in got and "spare crane" in got, got,
                "both, as taken out")
        r.check("The second editor's two are shown as new", "night shift" in got and "hatch seal" in got, got, "both, as added")


@scenario("W19", "Version 3 of a figure was approved and version 2 is in the volume", 900)
def w19(r):
    ui = r.ui
    fig = "Graphic review/A2614_Fig_C2RS-ConOps_v%d.png"
    with r.step("Version 3 is approved in Graphics Review", must=True):
        start(r)
        page(ui, "Graphics Review")
        ui.click("Upload", kind="button")
        if ui.has("Add a File From This PC...", kind="button"):
            ui.click("Add a File From This PC...", kind="button")
        ui.pick_files(r.f(fig % 2))
        ui.wait_for("ConOps", 60)
        ui.click("Upload new version", kind="button")
        if ui.has("Add a File From This PC...", kind="button"):
            ui.click("Add a File From This PC...", kind="button")
        ui.pick_files(r.f(fig % 3))
        ui.settle()
        ui.click("Approved As-Is", kind="button")
        ui.settle()
        got = r.read()
        r.check("The new version is approved", "ou decided Approved As-Is" in got, got, "Approved As-Is")
        r.check("It is known by its own number, 3", "v3" in got, got, "v3, as the file is named")
    with r.step("The draft still holds version 2", must=True):
        p = os.path.join(r.folder, "A2614 Vol II Management - Red team.docx")
        PM.say(r.f(V2), p, ["Figure 9-1 shows the concept of operations."], heading="Concept of Operations", picture=r.f(fig % 2))
        in_volume(r, p, "Volume II:")
        if ui.has("older than the approved"):                    # 4.358.0 (ID-1): the window that says so as the draft is added
            r.note("As the draft is added", r.read())
            ui.click("Close", kind="button")
            ui.settle()
    with r.step("The app names the old one"):
        got = report(r)
        r.check("Submission Check says the figure is not the approved one", "version 3 is approved" in got.lower(), got,
                "ConOps in Volume II is v2; v3 was approved")
        page(ui, "Drafts")
        ui.click("Graphics", kind="tab")
        ui.settle()
        got = all_words(r)
        r.note("The graphics list", got)
        r.check("The graphics list has the figure, its version and its decision", "v3" in got and "Approved" in got, got, "ConOps, v3 approved, v2 in Volume II")


@scenario("W20", "A partner's section arrives in its own template, with its own terms", 900)
def w20(r):
    ui = r.ui
    with r.step("Our draft is read and five terms are on the list with our meanings", must=True):
        start(r)
        draft(r, VOL + "Author draft.docx")
        scan(r, "A2614 Vol I Technical")
        ui.wait_for("The window answers again", 240, gone=True)
        ui.settle()
        done = []
        for t in sorted(set(PM.CLASH.values())):
            try:
                decide(ui, t, "Test meaning of " + t)
                done.append(t)
            except Exception as e:  # noqa: BLE001
                r.note("Not to decide in our draft: " + t, e)
        r.check("Terms of ours that the partner uses in another sense are on the list", len(done) >= 2, done, "two or more of " + ", ".join(sorted(PM.CLASH.values())))
    with r.step("The partner's section comes in and is read", must=True):
        p = PM.partner(os.path.join(r.folder, "Partner section - Ground Station Operations.docx"))
        in_volume(r, p, "Volume I:")
        page(ui, "Decide")
        ui.settle()
        if ui.has("Check it", kind="button"):
            ui.click("Check it", kind="button")
        else:
            scan(r, "Partner section")
        ui.wait_for("% done", 240, gone=True)
        ui.wait_for("The window answers again", 240, gone=True)
        ui.settle()
        r.note("Acronyms after", r.read())
        r.check("The partner's section was read", "Partner section" in r.read() or "(Documents)" in r.read(), r.read(), "its name in what Scan again reads")
    with r.step("The five clashes are listed"):
        got = all_words(r)
        page(ui, "Lists")
        ui.settle()
        got += " | " + all_words(r)
        page(ui, "First use")
        ui.settle()
        got += " | " + all_words(r)
        r.note("Decide, Lists and First Use", got)
        for full, t in PM.CLASH.items():
            r.check("The partner's meaning is raised: " + t, full.lower() in got.lower(), got, full)
    with r.step("The styles that are not ours are listed"):
        page(ui, "Drafts")
        ui.click("Check a Draft", kind="button")
        ui.settle()
        ui.click("Partner section", part=True, kind="row", box=True)
        ui.click("Check", kind="button")
        ui.settle()
        ui.wait_for("Checking", 120, gone=True)
        first = next((x for x in rows(ui) if x.startswith("Captions") or x.startswith("Area")), None)
        got = " | ".join(every_row(ui, first)) if first else all_words(r)
        r.note("Check a Draft", got)
        r.check("It names the partner's styles or fonts", any(w in got for w in ("Partner Body", "Partner Heading", "Verdana", "Calibri")), got,
                "Partner Heading, Partner Body, Calibri, Verdana")


@scenario("W21", "After the first submission the customer asks for a final revision", 900)
def w21(r):
    ui = r.ui
    with r.step("Volume I goes in as submitted", must=True):
        start(r)
        src = r.f(VOL + "Gold team.docx")
        draft(r, VOL + "Gold team.docx")
        page(ui, "After Submission")
        ui.click("Mark submitted...", kind="button")
        ui.click("OK", kind="button")
        ui.settle()
        r.check("It is marked submitted", "Submitted 20" in r.read(), r.read(), "Submitted, with the time")
    with r.step("The customer changes an instruction, and two drafts follow", must=True):
        ui.click("Documents", kind="button")
        ui.click("Add Documents...")
        ui.pick_files(r.f("Section L Instructions to Offerors (Amendment 0001).docx"))
        ui.wait_for("Add 1 Document", 90)
        new_versions(ui, "Section L Instructions to Offerors")
        ui.click("Add 1 Document", part=True)
        ui.wait_for("New versions", 60)
        ui.click("Done", kind="button")
        for n, where in ((1, 5), (2, 9)):
            p = os.path.join(r.folder, "A2614 Vol I Technical - Revision %d.docx" % n)
            r.note("Revision %d changed" % n, PM.reworded(src, p, {5: "Revision one adds the spare pallet."} | ({} if n == 1 else {where: "Revision two adds the second crane."})))
            add_documents(r, [p], more=lambda u: new_versions(u, "A2614 Vol I Technical - Gold team"))
            if ui.has("New versions"):
                ui.click("Done", kind="button")
    with r.step("What changed is told against what was submitted, not the last draft"):
        page(ui, "Overview")
        got = r.read()
        r.check("The board says the effort was submitted and is in revision", "submitted" in got.lower().replace("marked submitted", ""), got, "submitted, in revision")
        page(ui, "Documents")
        got = all_words(r)
        r.check("The draft that was submitted is marked", "submitted" in got.lower(), got, "Draft 1, submitted")
        ui.click("Compare with Draft 2", part=True)
        ui.settle()
        offers = ui.ask(lambda: [c.itemText(i) for c in ui.app.allWidgets() if type(c).__name__ == "QComboBox" and c.isVisible()
                                 for i in range(c.count())])
        r.check("Compare offers the newest draft beside the submitted one", "Revision 2" in str(offers), offers, "all three drafts to pick from")
        ui.click("Choose...", kind="button", near="Later")                 # the way round: pick the newest from its folder
        ui.pick_files(os.path.join(r.folder, "A2614 Vol I Technical - Revision 2.docx"))
        ui.settle()
        ui.click("Compare", kind="button")
        ui.settle()
        got = all_words(r)
        r.note("The submitted draft beside the next one", got)
        r.check("Picked as a file, both revisions' changes show against the submitted draft", "spare pallet" in got and "second crane" in got, got, "both revisions' changes, 2 passages")


@scenario("W22", "Editing starts while two sections are still being written", 900)
def w22(r):
    ui = r.ui
    with r.step("Four new sections, two of them not finished", must=True):
        start(r)
        p = os.path.join(r.folder, "A2614 Vol I Technical - Red team.docx")
        PM.sections(r.f(VOL + "Red team.docx"), p, {"Loading Plan": False, "Night Shift Plan": True, "Crane Plan": False, "Hatch Plan": True})
        in_volume(r, p, "Volume I:")
    with r.step("Copy Review covers the finished ones and says which are not ready"):
        copy_review(r, "A2614 Vol I")
        got = all_words(r)
        r.note("Copy Review", got)
        r.check("The finished sections are edited", "utilize" in got.lower() or "in order to" in got.lower(), got, "utilize, in order to")
        for h in ("Night Shift Plan", "Hatch Plan"):
            r.check("It says this one is still being written: " + h, "TBD: " + h in got, got, h + ", not ready")
    with r.step("Drafts, Status tells the unfinished from the finished"):
        page(ui, "Drafts")
        ui.click("Read the drafts", kind="button")
        ui.settle()
        ui.wait_for("Not read yet", 120, gone=True)
        got = " | ".join(every_row(ui, "Executive Summary")) if "Executive Summary" in rows(ui) else all_words(r)
        r.note("Status", got)
        for h in ("Night Shift Plan", "Hatch Plan"):
            r.check("It is not called finished: " + h, beside(ui, h) == "Under way", beside(ui, h), h + ", under way")
    with r.step("Submission Check finds the words left in"):
        got = report(r)
        says(r, "It counts the placeholders: the draft's own one and these two", ["3 placeholders"], "3 placeholders", got)


@scenario("W23", "The final read: the PDF differs from the Word file", 900)
def w23(r):
    ui = r.ui
    with r.step("The Gold draft and a clean final PDF", must=True):
        start(r)
        draft(r, VOL + "Gold team.docx")
        report(r)
        set_pdf(r, r.f(FINAL))
        clean = report(r)
        r.keep(clean=clean[-6000:])
    with r.step("The same PDF with two pages swapped, a bookmark gone, a comment and a blank page", must=True):
        p = os.path.join(r.folder, "NOIA-26-R-0042_Meridian Orbital Systems_VolI.pdf")
        made = PM.spoiled(r.f(FINAL), p, blank=30)
        r.note("What was done to the PDF", made)
        set_pdf(r, p)
        got = report(r)
        new = " | ".join(x for x in got.split(" | ") if x not in clean.split(" | "))
        r.note("What the report says now and did not before", new)
        r.check("The pages out of order are named", "20 and 21 are swapped" in new, new, "pages 20 and 21")
        r.check("The bookmark that is gone is named", "bookmark" in new.lower(), new, made["bookmark gone"])
        r.check("The comment left in is named", "comment" in new.lower() or "rita" in new.lower(), new, "a comment on page 10")
        r.check("The blank page is named", "31" in new, new, "page 31")


def set_pdf(r, path):
    ui = r.ui
    ui.click("A2614 Vol I Technical", part=True, kind="row")
    ui.click("Set the PDF...", kind="button")
    ui.pick_files(path)
    ui.settle()


def by_itself(r, seconds=200):
    """Wait, with a window of the person's open, for the app to add a file by itself (its panel says so). It looks when a
    page is opened and every 3 minutes. True: it started one behind the window. False: it held back the whole time, as it
    should since 4.353.2 (D60); kept() then sees that the colleague's files come in afterwards, or the try proves nothing."""
    ui, end = r.ui, time.time() + seconds

    def line():
        from PySide6.QtWidgets import QLabel
        return " ".join(x.text() for w in ui.app.topLevelWidgets() if hasattr(w, "statusBar") for x in w.findChildren(QLabel) if x.isVisible())
    while time.time() < end:
        if re.search(r"(Reading|Adding) \d+ document", ui.ask(line)):
            r.note("The app started to add a file behind the open window")
            return True
        time.sleep(0.02)
    r.note("The app started nothing by itself in %d seconds with the window open" % seconds)
    return False


def saved_beside(r):
    """A colleague saves a long volume and a long PDF in the effort's folder: the app will read them for some seconds."""
    into = os.path.join(r.folder, "Efforts", "C2RS", "03_Briefings and Approvals")
    for n in ("Stress - 340 page Word volume.docx", "Stress - 400 page specification (7,200 requirements).pdf"):
        shutil.copy(r.f(n), into)


def not_yet_in(r):
    """The colleague's files are not in the list when the person's window opens: else the moment is gone."""
    if r.ui.has(BESIDE, part=True):
        raise StepFailed("The moment was missed: the app had read the files before the window opened, so this try says nothing")


def kept(r, started):
    ui = r.ui
    page(ui, "Documents")
    if not started:
        ui.wait_for(BESIDE, 260, part=True)
        r.check("What the app held back comes in once the window is closed", True, "listed on Documents", "the colleague's files")
    ui.wait_for("Reading 1 document", 90, gone=True)
    ui.settle()
    got = all_words(r)
    line = got.split("A2614 Vol II Management")[-1][:120]
    r.check("The draft has the type picked for it", "Deliverable Draft" in line and "Draft 1" in line, line, "Word, Internal, Draft 1, Deliverable Draft")
    page(ui, "Submission Check")
    r.check("Submission Check knows the draft", "Vol II Management" in r.read(), r.read(), "the volume listed")


@scenario("N10", "The app adds a file by itself while the person picks one to add", 900)
def n10(r):
    """Found while W19 was tried: the app closed. A fault to repeat, not one of the twelve."""
    ui = r.ui
    with r.step("The file window is open when the effort's matrix comes in, then a draft is picked", must=True):
        with_section_l(r)
        saved_beside(r)
        page(ui, "Documents")
        not_yet_in(r)
        ui.click("Add Documents...")
        r.keep(started=by_itself(r))
        ui.pick_files(r.f(V2))
        ui.wait_for("Add 1 Document", 90)
        ui.choose("No Type", "Deliverable Draft", part=True)
        ui.choose("Pick a volume", "Volume II:", part=True)
        ui.click("Add 1 Document", part=True, seconds=20)
        ui.settle()
    with r.step("The draft is there as it was filled in"):
        kept(r, r.kept["started"])


@scenario("N11", "The app adds a file by itself while the person fills in Add Documents", 900)
def n11(r):
    """Found while W13 and W14 were tried: the app closed once, and once the type, volume and folder were lost."""
    ui = r.ui
    with r.step("The window is filled in when the effort's matrix comes in, then Add is pressed", must=True):
        with_section_l(r)
        saved_beside(r)
        page(ui, "Documents")
        not_yet_in(r)
        ui.click("Add Documents...")
        ui.pick_files(r.f(V2))
        ui.wait_for("Add 1 Document", 90)
        ui.choose("No Type", "Deliverable Draft", part=True)
        ui.choose("Pick a volume", "Volume II:", part=True)
        r.keep(started=by_itself(r))
        ui.click("Add 1 Document", part=True, seconds=20)
        ui.settle()
    with r.step("The draft is there as it was filled in"):
        kept(r, r.kept["started"])
