"""Standards, templates, words, facts, programs, notes and meetings: S18, S19, S24, S32, S34 and N1 to N8 (new since 4.68.0)."""
import os

from blocks import add_documents, decide, new_effort, page, shred, to_row
from run import scenario
from scripts.acronyms import terms
from scripts.drafts import VOL, draft, with_section_l
from scripts.ways import read_draft_1


def template_in(r, where, name="C2RS Effort Template.dotx"):
    ui = r.ui
    page(ui, where)
    ui.click("Bring in from a Word file...")
    ui.pick_files(r.f(name))
    ui.settle()


def press_bring_in(ui):
    """The button at the foot of the window says how many: Bring in 3 parts."""
    ui.click(next((t for k, t, on in ui.screen() if k == "button" and on and t.startswith("Bring in ") and t.split()[2][:1].isdigit()),
                  "Bring in the ticked rows"), kind="button")
    ui.settle()


@scenario("S18", "An effort with the customer's font, one with no rules", 900)
def s18(r):
    ui = r.ui
    with r.step("No customer rule: every value is the Global set's", must=True):
        new_effort(r, "No rules")
        page(ui, "Formatting")
        r.shows("No formatting rule yet", "It says there is no customer rule")
        got = r.read()
        r.check("Values say where they come from", "(Efforts)" in got, got, "the set's name beside each value")
    with r.step("Change the body size for this effort only"):
        ui.choose("11 pt (Efforts)", "New Value...")
        ui.settle()
        r.note("What New Value asks", r.read())
        ui.type("12", "11.0 pt")
        ui.click("Save", kind="button")
        ui.settle()
        got = r.read()
        r.check("The value is the effort's now", "No rules" in got and "12 pt" in got, got, "12 pt, from this effort")
        r.note("Formatting after", got)
    with r.step("The Global set did not change"):
        page(ui, "Template Sets")
        r.shows("Body 11 pt", "Efforts still says 11 pt")


@scenario("S19", "Styles and Quick Parts from the effort's template", 900)
def s19(r):
    ui = r.ui
    with r.step("Quick Parts come in", must=True):
        new_effort(r, "C2RS")
        template_in(r, "Quick Parts")
        got = r.read()
        for x in r.key("Quick Parts key", Template="C2RS Effort Template.dotx"):
            r.check("Offered: " + x["Name"], x["Name"] in got, got, x["Name"], "Quick Parts key")
        press_bring_in(ui)
        page(ui, "Quick Parts")
        r.note("Quick Parts after", r.read())
    with r.step("Styles come in", must=True):
        template_in(r, "Styles")
        got = r.read()
        r.check("Paragraph and character styles are told apart", "Paragraph style" in got, got, "the kind on each row")
        press_bring_in(ui)
        page(ui, "Styles")
        r.shows("AA Body Text", "The style is in the effort's set")
    with r.step("Make the template"):
        ui.click("Make the Template")
        ui.settle()
        r.note("After Make the Template", r.read())
        r.check("A Word template was made", bool(r.made(".dotx")), r.made(".dotx"), "a .dotx in the effort's folder")


@scenario("S24", "A program, not an effort", 900)
def s24(r):
    ui = r.ui
    with r.step("Start the program", must=True):
        new_effort(r, "C2RS")
        ui.click("C2RS \u25be", kind="label")
        ui.click("Start a program...", kind="menu")
        ui.type("Halo Relay", enter=True)
        ui.wait_for("No program documents yet", 30)
        r.check("Shred, Drafts and Matrix are not in a program's menu", not ui.has("Shred", part=False, kind="button"), r.read())
    with r.step("Its documents come in", must=True):
        files = [f for f in r.folder_files("Program documents - Halo Relay (not an effort)") if f.lower().endswith((".docx", ".pdf", ".xlsx", ".pptx"))]
        add_documents(r, files)
        r.note("Documents", r.read())
    with r.step("Its acronyms are its own"):
        ui.click("Acronyms", kind="button")
        ui.settle()
        r.note("Acronyms in the program", r.read())
        ui.click("Halo Relay \u25be", kind="label")
        ui.click("Switch to C2RS", kind="menu")
        page(ui, "Lists")
        got = r.read()
        r.check("Nothing of the program is on the effort's list", "HRA" not in got, got, "no HRA in C2RS")


@scenario("S32", "Drafts against the approved facts", 900)
def s32(r):
    ui = r.ui
    with r.step("The facts and the Red team draft are in", must=True):
        with_section_l(r)
        draft(r, VOL + "Red team.docx")
        add_documents(r, [r.f("C2RS Wall of Truth (approved facts).xlsx")], "Reference")
        ui.click("Drafts", kind="button")
        ui.settle()
        r.note("Drafts", r.read())
    with r.step("There is one place to load the facts and check a draft"):
        page(ui, "Facts and Numbers")                            # 4.355.0 and 4.363.0: it took the Wall of Truth's place
        ui.settle()
        got = r.read()
        r.note("Facts and Numbers", got)
        r.check("The approved facts have their place", "approved way to state each fact" in got, got, "Facts and Numbers", "Wall of Truth key")
        page(ui, "Drafts")
        ui.click("Check a Draft", kind="tab")
        ui.settle()
        got = r.read()
        r.note("Check a Draft", got)
        r.check("The Red team draft can be checked there", "Red team.docx" in got.split("Files to Check")[-1], got, "the draft under Files to Check")


@scenario("S34", "Kickoff notes to tasks", 600)
def s34(r):
    ui = r.ui
    with r.step("A meeting", must=True):
        new_effort(r, "C2RS")
        page(ui, "Schedule")
        ui.click("Meetings")
        ui.click("+ Meeting")
        ui.type("Kickoff", enter=True)
        ui.settle()
        got = r.read()
        r.check("The meeting is listed", "Kickoff" in got, got, "Kickoff")
        r.note("The meeting", got)
    with r.step("Its action items become tasks"):
        ui.click("Tasks")
        ui.click("Add a task...")
        ui.settle()
        r.note("What a task asks", r.read())


@scenario("N1", "A note from anywhere, sorted later", 600)
def n1(r):
    ui = r.ui
    with r.step("Write a note while on Documents", must=True):
        new_effort(r, "C2RS")
        page(ui, "Documents")
        ui.click("Add a Note", kind="button")
        ui.type("Ask contracts about the OCI form", "What you heard")
        ui.click("Save", kind="button")
        ui.settle()
    with r.step("It waits on Overview, Notes"):
        page(ui, "Notes")
        r.shows("OCI form", "The note is there")
        r.shows("To Sort", "It is under To Sort")
    with r.step("The words can be changed and the note taken away"):
        r.note("Notes", r.read())


@scenario("N2", "Words and Terms: one phrase added, taken out and put back", 600)
def n2(r):
    ui = r.ui
    with r.step("Banned Phrases opens with its rows", must=True):
        new_effort(r, "C2RS")
        page(ui, "Words and Terms")
        ui.click("Banned Phrases", kind="row")
        r.shows("31 phrases", "The count is said")
    with r.step("Remove one and undo"):
        ui.click("leverage", kind="row")
        ui.click("Remove", kind="button")
        ui.settle()
        r.shows("30 phrases", "One fewer")
        ui.click("Undo", kind="button")
        ui.settle()
        r.shows("31 phrases", "It is back")


@scenario("N3", "A page-limited effort starts from its own set", 600)
def n3(r):
    ui = r.ui
    with r.step("A new set made from Page-Limited Efforts", must=True):
        new_effort(r, "C2RS")
        page(ui, "Template Sets")
        ui.click("New Set")
        ui.type("Short Volumes", "Name")
        ui.choose("Efforts", "Page-Limited Efforts", near="Start with the values from")
        ui.click("Create Set")
        ui.settle()
        r.shows("Short Volumes", "The set is listed")
    with r.step("The effort can move to it"):
        page(ui, "Formatting")
        ui.click("Starts from the Global set", part=True, kind="button")
        ui.settle()
        got = r.read()
        r.check("The new set is offered", "Short Volumes" in got, got, "Short Volumes")


@scenario("N4", "Authors: people added, sections given", 900)
def n4(r):
    ui = r.ui
    with r.step("Three people join", must=True):
        with_section_l(r)
        shred(ui, "Section L Instructions to Offerors.docx", limit=3)
        page(ui, "Authors")
        ui.click("Add people...")
        ui.type("Ana Ruiz, Ben Cole, Cy Park", "Name One")
        ui.click("Add", kind="button")
        ui.settle()
        got = r.read()
        for n in ("Ana Ruiz", "Ben Cole", "Cy Park"):
            r.check("Listed: " + n, n in got, got, n)
    with r.step("A section is given to one of them"):
        page(ui, "Outline")
        r.note("Outline: how a section is given to a person", r.read())
        page(ui, "Matrix")
        r.note("Matrix: how a section is given to a person", r.read())


@scenario("N5", "Suggest Meanings, then the author's queue", 900)
def n5(r):
    ui = r.ui
    with r.step("The draft is read", must=True):
        read_draft_1(r)
    with r.step("Suggest Meanings"):
        ui.click("Suggest Meanings")
        ui.settle()
        r.note("What it does", r.read())
        ui.key("Escape")
        page(ui, "Decide")
        to_row(ui, "C2RS")
        ui.click("C2RS", kind="row")
        ui.click("Tag: Author Review", kind="button")
        ui.settle()
        r.check("It left the list to decide", "C2RS" not in terms(ui), "still on Decide")


@scenario("N6", "Back up, change something, put the earlier copy back", 900)
def n6(r):
    ui = r.ui
    with r.step("One term decided and a backup made", must=True):
        read_draft_1(r)
        decide(ui, "C2RS", "Cislunar Cargo Resupply Services")
        page(ui, "Effort Backup")
        where = os.path.join(r.folder, "Backups")
        os.makedirs(where, exist_ok=True)
        ui.click("Change the folder...")
        ui.pick_files(where)
        ui.settle()
        ui.click("Back up now")
        ui.settle()
        r.check("A copy is in the folder", any(f for _d, _s, f in os.walk(where)), os.listdir(where), "a dated copy")
    with r.step("Another term is decided, then the copy goes back"):
        decide_after(r)
        page(ui, "Effort Backup")
        ui.click("Put back an earlier copy...")
        ui.settle()
        r.note("What it asks", r.read())


def decide_after(r):
    page(r.ui, "Decide")
    r.ui.settle()
    decide(r.ui, "MOC", "Mission Operations Center")


@scenario("N7", "Roles: the menu for each job", 600)
def n7(r):
    ui = r.ui
    with r.step("Each role's tools", must=True):
        new_effort(r, "C2RS")
        page(ui, "Settings")
        ui.click("Roles", kind="row")
        ui.click("Hide the tools that are not for my role")
        ui.settle()
        r.note("The menu for the proposal manager", [t for k, t, _on in ui.screen() if k == "button"][:20])
        r.check("Settings can still be reached", ui.has("Settings", part=False, kind="button"), r.read(), "Settings in the menu")
    with r.step("Back again"):
        ui.click("Hide the tools that are not for my role")
        ui.settle()
        r.check("Every tool is back", ui.has("Redlining", part=False, kind="button"), r.read(), "Redlining in the menu")


@scenario("N8", "Readability and the effort's style sheet", 900)
def n8(r):
    ui = r.ui
    with r.step("Readability on the draft", must=True):
        with_section_l(r)
        draft(r, VOL + "Red team.docx")
        page(ui, "Readability")
        if ui.has("Select a Document", kind="chooser"):
            ui.choose("Select a Document", "A2614 Vol I", part=True)
        ui.click("Read", kind="button")
        ui.settle()
        ui.wait_for("grade", 120)
        r.note("Readability", r.read())
    with r.step("The style sheet goes out"):
        page(ui, "Style Sheet")
        ui.click("Export the style sheet...")
        ui.pick_files(os.path.join(r.folder, "style sheet.docx"))
        ui.settle()
        r.check("A file was made", bool(r.made("style sheet.docx")) or os.path.isdir(r.folder) and any(
            f.startswith("style sheet") for f in os.listdir(r.folder)), os.listdir(r.folder), "style sheet")
