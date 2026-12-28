"""What a person does again and again, in today's words (4.353.0). A script says what it wants; this file knows the
clicks. When a button is renamed, change it here once."""
import os
import time

from drive import StepFailed

PAGES = {                      # page: the menu line, then the tab
    "Overview": ("Overview",), "Schedule": ("Overview", "Schedule"), "Authors": ("Overview", "Authors"),
    "Customer Q&A": ("Overview", "Customer Q&&A"), "Notes": ("Overview", "Notes"), "Customer": ("Overview", "Customer"),
    "Documents": ("Documents",), "Shred": ("Shred", "Shred"), "Matrix": ("Shred", "Matrix"), "Outline": ("Shred", "Outline"),
    "Setup": ("Shred", "Setup"), "Decide": ("Acronyms", "Decide"), "Lists": ("Acronyms", "Lists"),
    "First use": ("Acronyms", "First use"), "Copy Review": ("Technical Editing", "Copy Review"),
    "Style Sheet": ("Technical Editing", "Style Sheet"), "Readability": ("Technical Editing", "Readability"),
    "Facts and Numbers": ("Technical Editing", "Facts and Numbers"),
    "Rules": ("Rules",), "Graphics Review": ("Graphics Review",), "Drafts": ("Drafts",), "Redlining": ("Redlining",),
    "Deliverables": ("Submit", "Deliverables"), "Submission Check": ("Submit", "Submission Check"),
    "After Submission": ("Submit", "After Submission"), "Styles": ("Styles",), "Formatting": ("Formatting",),
    "Quick Parts": ("Quick Parts",), "Template Sets": ("Template Sets",), "Words and Terms": ("Words and Terms",),
    "Effort Activity": ("Effort Activity",), "Effort Backup": ("Effort Backup",), "Settings": ("Settings",)}


def page(ui, name):
    menu = PAGES[name]
    ui.click(menu[0], kind="button")
    if len(menu) > 1:
        ui.click(menu[1], kind="tab", part=menu[0] == "Acronyms")


def new_effort(r, name, where=None):
    """Start an effort in a folder of its own under the run's folder."""
    ui = r.ui
    where = where or os.path.join(r.folder, "Efforts")
    os.makedirs(where, exist_ok=True)
    ui.click("Start an effort")
    ui.type(name, "Effort name")
    ui.click("Choose...")
    ui.pick_files(where)
    ui.click("Create effort")
    ui.wait_for("The deliverables board", 30)


def set_all(ui, kind=None, folder=None):
    """In Add Documents: the type and the folder of every file. One file has only its own row to set."""
    many = ui.has("Set All Files To")
    for now, want in (("Type", kind), ("Folder", folder)):
        if want and many:
            ui.choose(now, want, near="Set All Files To")
        elif want:
            ui.choose("No Type" if now == "Type" else "The Effort's Folder", want)


def add_documents(r, files, kind=None, folder=None, more=None):
    """Add files on Documents. kind and folder as the choosers say them. more(ui): what else to do before Add."""
    ui = r.ui
    page(ui, "Documents")
    if ui.has("Reading 1 document"):                       # the app reads a file it saw in a watched folder: Add waits
        t0 = time.time()
        ui.wait_for("Reading 1 document", 900, gone=True)
        r.note("Add Documents was off while the app read a file by itself, seconds", round(time.time() - t0))
    for go in (1, 2, 3):                         # the "Added" panel can push the button down as it is pressed
        ui.click("Add Documents...")
        if ui.ask(ui._file_window) is not None:
            break
        time.sleep(1)
    ui.pick_files(*files)
    ui.wait_for("Add %d Document" % len(files), 900)               # a very large workbook takes minutes
    set_all(ui, kind, folder)
    if more:
        more(ui)
    ui.click("Add %d Document" % len(files), part=True, seconds=20)
    ui.settle()
    doing = "Adding %d document" % len(files)
    if ui.has(doing):                                      # a very large file: what it says of the versions comes at the end
        ui.wait_for(doing, 900, gone=True)
        ui.settle()
    if ui.has("Done", part=False, kind="button") and not ui.has("New versions"):
        r.note("What the app says after adding", r.read())       # a change notice, or attachments not here
        ui.click("Done", kind="button")
        ui.settle()


def rows(ui):
    return [" ".join(t.split()) for k, t, _on in ui.screen() if k == "row"]


def number(ui, words):
    """The number in the first thing on the screen that holds these words: "Not Marked Yet: 52" gives 52."""
    import re
    for _k, t, _on in ui.screen():
        if words.lower() in t.lower():
            m = re.search(r"\d[\d,]*", t.lower().split(words.lower(), 1)[1]) or re.search(r"\d[\d,]*", t)
            if m:
                return int(m.group().replace(",", ""))
    raise StepFailed("no number beside: " + words)


def customer(r, *names, folder="02_Customer Documents"):
    add_documents(r, r.f(*names) if len(names) > 1 else [r.f(names[0])], "Customer Doc", folder)


def shred(ui, name, limit=400, scan=0):
    """Open a document on Shred and take the app's suggestion on every piece that has one. Pieces with none are
    marked Not a Requirement. (suggestions taken, marked Not a Requirement).
    scan: seconds to let a scanned file be read first; it has no pieces until then."""
    page(ui, "Shred")
    ui.settle()
    name = os.path.splitext(name)[0]
    if not ui.has(name, kind="chooser"):
        now = "Pick a document to shred" if ui.has("Pick a document to shred", kind="chooser") else next(
            t for k, t, _on in ui.screen() if k == "chooser")
        ui.choose(now, name, part=True)
    ui.wait_for("Marked in this document", 180)
    ui.wait_for("making a PDF copy", 240, gone=True)
    if scan:
        ui.wait_for("Not Marked Yet", scan)
    asked = set()
    shots, ui.shots_on = ui.shots_on, False      # dozens of the same step: a picture of each would slow the run
    try:
        return _mark(ui, limit, asked)
    finally:
        ui.shots_on = shots


def _mark(ui, limit, asked):
    took = other = waits = 0
    stuck = {}
    ui.wait_for("making a PDF copy", 600, gone=True)       # no piece can be selected before the page is there
    while took + other < limit:
        at = piece(ui)
        if at not in asked and ui.has("Leave it on its own", kind="button"):
            asked.add(at)
            ui.click("Take it", kind="button")   # the criterion goes with the instruction above it
        elif ui.has("Take the suggestion", kind="button"):
            ui.click("Take the suggestion")
            took += 1
        elif ui.has("Confirm", kind="button") and ui.has("Not a Requirement", kind="button"):
            ui.click("Confirm", kind="button")   # a formatting suggestion says Confirm
            took += 1
            if piece(ui) == at and piece(ui):
                stuck[at] = stuck.get(at, 0) + 1
                if stuck[at] > 3:
                    raise StepFailed("Confirm is pressed and the piece stays: " + at)
        elif ui.has("Keep", kind="button") and any(k == "button" and t.startswith("Use ") for k, t, _on in ui.screen()):
            ui.click(next(t for k, t, _on in ui.screen() if k == "button" and t.startswith("Use ")))
            took += 1                            # the customer's size or font for this effort
        elif ui.has("Not Marked Yet"):
            was = left(ui)
            ui.click("Not Marked Yet", part=True)
            if not _piece_soon(ui):              # the page is still being made: a person looks, then presses again
                waits += 1
                if waits > 20:
                    raise StepFailed("Not Marked Yet selects nothing")
                continue
            waits = 0
            if ui.has("Confirm", kind="button") and ui.has("Not a Requirement", kind="button"):
                continue
            if ui.has("Take the suggestion", kind="button"):
                continue
            ui.click("Not a Requirement", kind="button")
            other += 1
            if left(ui) >= was:
                raise StepFailed("a piece stays Not Marked Yet after Not a Requirement")
        else:
            break
    return took, other


def piece(ui):
    """The number of the piece selected on Shred, as the pane's first line says it."""
    import re
    return next((t for k, t, _on in ui.screen() if k == "label" and re.match(r"\S+-\d+\S*(\s+\u00b7\s|$)", t.strip())), "")


def _piece_soon(ui, seconds=4):
    """The piece selected, once the pane beside the page has caught up."""
    end = time.time() + seconds
    while time.time() < end:
        if piece(ui):
            return piece(ui)
        time.sleep(0.3)
    return ""


def left(ui):
    """Pieces Shred still counts as not marked."""
    return 0 if ui.has("Everything is marked") else number(ui, "Not Marked Yet")


def scan(r, *names):
    """Send documents to the acronym tool: Select a Document..., tick, Read."""
    ui = r.ui
    page(ui, "Decide")
    ui.click("Select a", part=True, kind="button")
    ready = any(k == "button" and t == "Read" and on for k, t, on in ui.screen())      # the only document comes ticked
    for n in names if not (ready and len(names) == 1) else ():
        ui.click(n, part=True, kind="row", box=True)       # a click on the name does not tick it
    ui.click("Read")
    ui.wait_for("% done", 600, gone=True)                  # the bar goes when the last document is read
    ui.wait_for("to decide", 240, kind="label")
    ui.settle()


def new_versions(ui, *names):
    """In Add Documents: each row that looks like one of these documents is a new version of it."""
    for name in names:
        now = "New Document (looks like %s)" % name
        ui.choose(now, "Version of " + name, part=True)


def versions_added(r, n, review=False):
    """Press Add, then answer the window that sums up the new versions."""
    ui = r.ui
    ui.click("Add %d Document" % n, part=True)
    ui.wait_for("New versions", 60)
    r.note("What the app says of the new versions", r.read())
    ui.click("in What changed" if review else "Done", part=review)



def every_row(ui, on, stop=None, pages=200):
    """Every row of the list that holds `on` (a row now on the screen), scrolled from top to bottom as a person would.
    stop: end as soon as this row shows. Returns the row texts in order."""
    seen, was = [], None
    for _ in range(pages):
        now = rows(ui)
        seen += [x for x in now if x not in seen]
        if stop and stop in now:
            return seen
        if now == was:
            return seen
        new = [x for x in now if was is not None and x not in was and len(x) > 1 and now.count(x) == 1]
        if new:                                          # a row that just came up is in the list being scrolled: stay with it
            on = new[-1]
        was = now
        at = next((x for x in now if x == on), None) or next((x for x in now if len(x) > 1), None)
        if at is None:
            return seen
        on = at
        ui.wheel(3, at)
    return seen


def to_row(ui, words):
    """Scroll the list until this row shows."""
    if words not in rows(ui):
        first = next((x for x in rows(ui) if len(x) > 1), None)
        if first is not None:
            ui.wheel(-400, first)
            first = next((x for x in rows(ui) if len(x) > 1), None)
        if first is None or words not in every_row(ui, first, stop=words):
            raise StepFailed("no row in the list says: " + words)


def decide(ui, term, meaning=None):
    """On Decide: pick the term, give its meaning, add it to the effort's list."""
    to_row(ui, term)
    ui.click(term, kind="row")
    if ui.has("Keep %s Too" % term, kind="button"):          # part of a longer find here
        ui.click("Keep %s Too" % term, kind="button")
        ui.settle()
    if meaning and ui.has("No meaning found: type one", kind="field"):      # else the app found one, and it is kept
        ui.type(meaning, "No meaning found: type one")
    ui.click("Add to effort list")


def copy_review(r, name="A2614 Vol I"):
    """Copy Review's findings on a draft. The only draft is picked by itself, though not always at once."""
    ui = r.ui
    page(ui, "Copy Review")
    ui.settle()
    if ui.has("Select a Document", kind="chooser"):
        ui.choose("Select a Document", name, part=True)
    ui.click("Review", part=False, kind="button")
    ui.wait_for("Not reviewed yet", 180, gone=True)
    ui.settle()
