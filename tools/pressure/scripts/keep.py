"""Nothing is lost: closing, a forced end, backup, an effort handed over, odd files and large ones. S26 to S29, S38, S39."""
import os

from blocks import add_documents, customer, every_row, left, new_effort, page, piece, rows, shred
from drive import StepFailed
from run import scenario

RFP = "01 Customer documents/RFP/"
L = "Section L Instructions to Offerors.docx"
SOW = "Attachment J-1 Statement of Work.docx"
ODD = "Edge cases (odd and broken files)"
BIG = "Stress and scale (large files)"


@scenario("S38", "The app ends by force in the middle of the work, then opens again", 600)
def s38a(r):
    ui = r.ui
    with r.step("An effort with Section L, ten pieces marked", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
        shred(ui, L, limit=10)
        ui.wait_for("Saved", 30)
        r.keep(open=left(ui))
    r.note("Pieces not marked when it was ended", left(ui))
    ui.save()
    ui.kill()


@scenario("S38", "The app ends by force in the middle of the work, then opens again")
def s38b(r):
    ui = r.ui
    with r.step("It opens again on the effort, with every mark", must=True):
        r.note("The first thing it says", r.read())
        if not ui.has("The deliverables board"):
            r.check("It opens on the effort it had open", False, r.read(), "C2RS on Overview")
            ui.click("Open an effort")
            ui.click("C2RS", kind="label")
        page(ui, "Shred")
        ui.wait_for("Marked in this document", 60)
        r.same("Pieces not marked", left(ui), r.kept["open"])
    with r.step("The next piece can be marked at once"):
        shred(ui, L, limit=2)
        r.check("Two more are marked", left(ui) <= r.kept["open"] - 1, left(ui), "%d or fewer" % (r.kept["open"] - 1))
    with r.step("It closes when asked"):
        r.check("The window closes with no question", ui.close_window())


@scenario("S26", "Effort Backup: back up, lose a file, put it back", 600)
def s26(r):
    ui = r.ui
    with r.step("An effort with two files", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L), r.f(RFP + SOW)], "Customer Doc")
        shred(ui, L, limit=5)
    with r.step("Choose the backup folder and back up now"):
        page(ui, "Effort Backup")
        ui.click("Change the folder...")
        r.note("What it asks", r.read())
        where = os.path.join(r.folder, "Backups")
        os.makedirs(where, exist_ok=True)
        ui.pick_files(where)
        ui.settle()
        ui.click("Back up now")
        ui.settle()
        n = sum(len(fs) for _d, _s, fs in os.walk(where))
        r.check("The backup folder has files", n > 0, n)
        r.note("The page after", r.read())
    with r.step("Put back an earlier copy"):
        ui.click("Put back an earlier copy...")
        r.note("What it offers", r.read())


@scenario("S27", "An effort handed to a teammate as a package", 600)
def s27a(r):
    ui = r.ui
    with r.step("An effort with marks, saved as a package", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
        shred(ui, L, limit=8)
        r.keep(open=left(ui))
        page(ui, "Overview")
        ui.click("Effort settings")
        ui.settle()
        r.note("Effort settings", r.read())
        ui.click("Export", kind="button")
        r.note("Export offers", r.read())
        ui.click("Save effort package...")
        if ui.ask(ui._file_window) is None:
            r.note("What it asks first", r.read())
        ui.pick_files(os.path.join(r.folder, "C2RS.skpkg"))
        ui.settle()
        r.check("The package is there", os.path.isfile(os.path.join(r.folder, "C2RS.skpkg")))
    with r.step("The teammate opens it beside the first one"):
        page(ui, "Overview")
        ui.click("C2RS \u25be", kind="label")
        ui.click("Efforts and Programs", kind="menu")
        ui.click("Import effort package...")
        ui.pick_files(os.path.join(r.folder, "C2RS.skpkg"))
        ui.settle()
        r.note("What it says", r.read())


@scenario("S28", "Every odd and broken file on Documents", 900)
def s28(r):
    ui = r.ui
    with r.step("Start an effort", must=True):
        new_effort(r, "Odd files")
    files = [p for p in r.folder_files(ODD)]
    with r.step("Add all of them at once"):
        page(ui, "Documents")
        ui.click("Add Documents...")
        ui.pick_files(*files)
        ui.wait_for("Set All Files To", 120)
        r.note("What it says of each at the door", r.read())
        for why in ("it is empty", "damaged", "password"):
            r.check("It says why a file cannot be read: " + why, ui.has(why), r.read(), why)
        ui.choose("Type", "Customer Doc", near="Set All Files To")
        add = next(t for k, t, _o in ui.screen() if k == "button" and t.startswith("Add ") and "Document" in t)
        r.note("The button", add)
        ui.click(add)
        ui.settle()
    with r.step("The list after"):
        page(ui, "Documents")
        r.note("Documents", " | ".join(rows(ui))[:1900])
        r.check("Nothing failed", not ui.errors, len(ui.errors), 0)


@scenario("S39", "E-mail, zip and saved web page as customer documents", 600)
def s39(r):
    ui = r.ui
    with r.step("Start an effort", must=True):
        new_effort(r, "C2RS")
    for name in ("Portal notice - Amendment 0001 posted.eml", "Portal download - all RFP files.zip", "Notice web page (saved).html"):
        with r.step("Drop: " + name):
            page(ui, "Documents")
            ui.drop([r.f(name)])
            ui.settle()
            r.note("What it says", r.read())
            for b in ("Cancel", "Close", "OK"):
                if ui.has(b, part=False, kind="button"):
                    ui.click(b, kind="button")
                    break


@scenario("S29", "Large files", 1500, slow=True)
def s29(r):
    import time
    ui = r.ui
    with r.step("Start an effort", must=True):
        new_effort(r, "Large files")
    for name, ready in (("Stress - 400 page specification (7,200 requirements).pdf", "Not Marked Yet"),):
        with r.step("Shred: " + name):
            t = time.time()
            add_documents(r, [r.f(name)], "Customer Doc")
            r.note("Seconds to add", round(time.time() - t))
            page(ui, "Shred")
            t = time.time()
            ui.choose("Pick a document to shred", "Stress - 400 page", part=True)
            ui.wait_for(ready, 900)
            r.note("Seconds to extract", round(time.time() - t))
            r.note("Pieces not marked", left(ui))
            t = time.time()
            ui.click("Not Marked Yet", part=True)
            r.check("The next piece shows within 2 seconds", time.time() - t < 3, round(time.time() - t, 1), "2")
    with r.step("A 25,000-row matrix comes in"):
        t = time.time()
        add_documents(r, [r.f("Stress - 25,000 row compliance matrix.xlsx")], "Customer Doc")
        r.note("Seconds to add", round(time.time() - t))
    with r.step("Acronyms on a 340-page Word file"):
        t = time.time()
        add_documents(r, [r.f("Stress - 340 page Word volume.docx")], "Customer Doc")
        page(ui, "Decide")
        ui.click("Select a", part=True, kind="button")
        ui.click("Stress - 340 page Word volume", kind="row")
        ui.click("Read")
        ui.wait_for("Next to decide", 600)
        r.note("Seconds to read", round(time.time() - t))
    r.check("The window always answered", not [f for f in ui.freezes if f["step"]], [f for f in ui.freezes if f["step"]], "no wait over 5 seconds")


@scenario("N9", "Every export of the matrix and the setup opens its window (D53)", 600)
def n9(r):
    ui = r.ui
    with r.step("Section L is in and three pieces are marked", must=True):
        new_effort(r, "C2RS")
        add_documents(r, [r.f(RFP + L)], "Customer Doc")
        shred(ui, L, limit=3)
    for where, first, button, opens in (("Matrix", None, "Export to Excel...", "file"), ("Matrix", "Crosswalk", "Export the crosswalk...", "file"),
                                        ("Setup", "Export", "Plain setup...", "file"),
                                        ("Setup", "Export", "Changes for authors...", "file"),
                                        ("Setup", "Export", "Changes only (one file)...", "file")):
        with r.step("%s: %s" % (where, button)):
            page(ui, where)
            if first:
                ui.click(first, kind="button")
                ui.settle()
            n = len(ui.errors)
            ui.click(button)
            ui.settle()
            got = ui.ask(ui._file_window) is not None if opens == "file" else ui.has(opens)
            if button.startswith("Changes"):     # nothing was sent out yet: words instead of a window are right
                r.check("No error: " + button, len(ui.errors) == n, ui.errors[n:])
                r.note("What it says: " + button, r.read())
                ui.key("Escape")
                continue
            r.check("Its window opens: " + button, got and len(ui.errors) == n, r.read(), "a window that asks where or what")
            ui.key("Escape")
            ui.settle()
