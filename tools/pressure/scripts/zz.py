import os
import papers_made as PM
from blocks import *
from run import scenario
from scripts.drafts import RFP, L, VOL, draft, with_section_l
V2 = "A2614 Vol II Management - Red team.docx"

def N(r, what): r.ui.settle(); r.note(what, r.read())

@scenario("Z1", "explore submit", 900)
def z1(r):
    ui = r.ui
    with r.step("setup", must=True):
        with_section_l(r, marked=True)
        add_documents(r, [r.f("Amendment 0001 (summary of changes).pdf")], "Customer Doc")
        draft(r, VOL + "Gold team.docx")
        draft(r, V2, "Volume II:")
        what = PM.package(r.f("_VolI.pdf"), os.path.join(r.folder, "Upload")); r.note("made", what)
    for p in ("Overview", "Schedule", "Customer", "Drafts", "Deliverables", "After Submission"):
        with r.step(p):
            page(ui, p); N(r, p)
    with r.step("check"):
        page(ui, "Submission Check"); ui.click("Check the newest drafts"); ui.wait_for("Checking the volumes", 300, gone=True); N(r, "report"); r.note("rows", " | ".join(every_row(ui, rows(ui)[0]))[:6000])
    with r.step("folder"):
        at = next(x for x in rows(ui) if "package folder" in x)
        ui.click(at, kind="row", double=True); N(r, "package page")
        r.note("everything", "\n".join("%s %s %s" % (k, t[:150], on) for k, t, on in ui.screen()))
    with r.step("wall"):
        page(ui, "Drafts"); ui.click("Wall of Truth", kind="tab"); N(r, "wall")
        ui.click("+ Truth...", part=True); N(r, "truth window"); r.note("everything", "\n".join("%s %s %s" % (k, t[:150], on) for k, t, on in ui.screen()))
        ui.key("Escape")
    with r.step("color"):
        page(ui, "Drafts"); ui.click("Color Reviews", kind="tab"); N(r, "color")
    with r.step("graphics"):
        page(ui, "Drafts"); ui.click("Graphics", kind="tab"); N(r, "graphics")
    with r.step("authors"):
        page(ui, "Authors"); N(r, "authors")
    with r.step("sub"):
        page(ui, "After Submission"); ui.click("Mark submitted..."); N(r, "mark"); 

@scenario("Z2", "explore drafts", 900)
def z2(r):
    ui = r.ui
    with r.step("setup", must=True):
        with_section_l(r)
        draft(r, VOL + "Author draft.docx")
    src = r.f(VOL + "Author draft.docx")
    a, b = os.path.join(r.folder, "A2614 Vol I Technical - Edit by one.docx"), os.path.join(r.folder, "A2614 Vol I Technical - Edit by two.docx")
    with r.step("two edits"):
        r.note("a", PM.reworded(src, a, {2: "First editor added this.", 8: "And first editor this."}))
        r.note("b", PM.reworded(src, b, {5: "Second editor added this.", 11: "And second editor this."}))
        page(ui, "Documents"); ui.click("Add Documents..."); ui.pick_files(a, b); ui.wait_for("Add 2 Documents", 90); N(r, "add window")
        r.note("everything", "\n".join("%s %s %s" % (k, t[:150], on) for k, t, on in ui.screen()))
        ui.click("Add 2 Documents", part=True); N(r, "after add")
        if ui.has("Done", part=False, kind="button"): ui.click("Done")
        page(ui, "Documents"); N(r, "docs"); r.note("rows", " | ".join(rows(ui)))
        ui.click("A2614 Vol I Technical", part=True, kind="row", right=True); N(r, "row menu")
        r.note("menu", " | ".join(t for k, t, _o in ui.screen() if k == "menu"))
        ui.key("Escape")
    with r.step("comments in word"):
        w = os.path.join(r.folder, "A2614 Vol I Technical - with comments.docx")
        PM.word_comments(src, w, [(1, "Rita Okafor", "Cut this paragraph."), (3, "Tom Alvarez", "Keep this paragraph.")])
        page(ui, "Drafts"); ui.click("Reviewer markups", kind="tab"); N(r, "markups")
        ui.click("Put a PDF's comments into my Word file..."); ui.settle(); ui.pick_files(r.f("Red team comments (Acrobat).pdf")); ui.wait_for("Making", 60, gone=True); N(r, "after pdf")
        if ui.ask(ui._file_window) is not None: ui.pick_files(src); N(r, "after word")
    with r.step("graphics review"):
        page(ui, "Graphics Review"); ui.click("Upload"); ui.pick_files(r.f("Graphic review/A2614_Fig_C2RS-ConOps_v2.png")); ui.wait_for("ConOps", 60)
        ui.click("Upload new version", part=True); N(r, "new version?")
        if ui.ask(ui._file_window) is not None: ui.pick_files(r.f("Graphic review/A2614_Fig_C2RS-ConOps_v3.png")); N(r, "v3 in")
        ui.click("Approved As-Is", kind="button"); N(r, "approved")
    with r.step("partner"):
        p = PM.partner(os.path.join(r.folder, "Bluewater section - Ground Station Operations.docx"))
        add_documents(r, [p], "Deliverable Draft"); page(ui, "Documents"); N(r, "docs")
        page(ui, "Drafts"); ui.click("Check a Draft"); N(r, "check a draft"); r.note("everything", "\n".join("%s %s %s" % (k, t[:150], on) for k, t, on in ui.screen()))
