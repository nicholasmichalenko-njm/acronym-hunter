"""The tools that work on a loose file, and the ones few people use, each on its own page (4.330.0; his words 2026-12-23 of the
top bar's Tools menu, 4.158.0: "a tools menu which i dont think I need"). Make a Word File from a PDF and Full Text are
Documents' (links under the list) and the start page's; Themes and Shred Accuracy are Shred's (More); the Training Library is Settings'.
Reviewer Markups stays on Redlining's and Drafts' pages, What Changed on Documents. One a role may not open is not offered.
Rules only; nothing leaves the PC."""
import menufocus as MF
from . import design as D

WORD, FULL = "Make a Word File from a PDF...", "Full Text..."
FILES = (("redline", WORD, "A Word file of a PDF or a picture, to mark up and return. No effort needed"),
         ("fulltext", FULL, "Every word in the files, as text"))
SHRED = (("sort", "Themes", "Cross-cutting themes on requirements, for filtering and assignments"),
         ("shredacc", "Shred Accuracy", "How well the reader finds requirements, on answer keys"))
TRAIN = ("training", "Training library...", "The picture lines that teach the reader, and sessions to correct them")   # TL1 (4.272.0)


def run(host, key, paths=None):
    """Open one of the tools. paths (tests): the files chosen for a tool that works on a file."""
    if key in ("sort", "shredacc", "training"):
        return host.go(key)
    return host.tools_page.open(key, paths)


def offered(host, key):
    """Whether this person has the tool here: their role opens it, and this copy of the app holds it."""
    if key == "training" and (not __import__("scifbuild").has("skqt.trainlibpage") or __import__("secure").ACTIVE):
        return False                                          # TL1: not in the SCIF build, nor in SCIF-ready
    return key not in MF.OFF and host.blocked(key) is None    # 4.355.0 (LU-5): Themes and Accuracy are out of sight


def links(host, gap):
    """Documents: the two file tools as links on the line under the list (it has no More menu: his words 2026-12-10)."""
    return "".join(f"{gap}<a href='{key}'>{text}</a>" for key, text, _tip in FILES if offered(host, key))


def buttons(host):
    """The start page's two, quiet."""
    return [D.button(text, "ghost", lambda _c=False, k=key: run(host, k), tip) for key, text, tip in FILES]


def fill_shred(page):
    """Shred's More: the two tools at its foot, as this person's role has them now."""
    m = page.focus_more.menu()
    if not hasattr(page, "tool_acts"):
        m.setToolTipsVisible(True); page.tool_line = m.addSeparator(); page.tool_acts = {}
        for key, text, tip in SHRED:
            a = page.tool_acts[key] = m.addAction(text, lambda k=key: run(page.host, k)); a.setToolTip(tip)
        m.aboutToShow.connect(lambda: fill_shred(page))
    for key, a in page.tool_acts.items():
        a.setVisible(offered(page.host, key))
    page.tool_line.setVisible(any(a.isVisible() for a in page.tool_acts.values()))


def training_button(host):
    return D.button(TRAIN[1], None, lambda: run(host, TRAIN[0]), TRAIN[2])
