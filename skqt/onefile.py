"""Check a Draft and Submission Check of one file, where their files are (4.158.0, QT2 of
claude/stationkeeper-acronyms-direction.md): buttons on Drafts and, while a program is open, on its Documents (once Quick
tools' cards). On Documents they take the selected Word documents (each one's newest version), else ask for a file. Check
a Draft changes nothing; Submission Check of a file checks it at once (skqt/quickcheck: in the effort open now, or kept
under the file's own name for a program, with Move to an effort... beside it). Rules only; nothing leaves the PC."""
import os

from PySide6.QtWidgets import QFileDialog

CHECK, SUBMIT = "Check a Draft...", "Submission Check of a file..."


def _ask(host, title, exts):
    paths, _ = QFileDialog.getOpenFileNames(host, title, "", f"{title.rstrip('.')} ({' '.join('*' + e for e in exts)})")
    return paths


def selected_docs(page, exts):
    """The selected Documents rows' newest files of these kinds, on this PC."""
    from .docstatus import path_of
    lib = getattr(page, "lib", None)
    out = []
    for i in (page.selected_ids() if lib is not None else []):
        p = path_of(page, lib.doc(i))
        if p and os.path.isfile(p) and os.path.splitext(p)[1].lower() in exts and p not in out:
            out.append(p)
    return out


def check_draft(host, paths=None):
    """Check a Draft (Audit) on the files: changes nothing."""
    from .toolshome import OFFICE
    if paths is None:
        paths = _ask(host, "Check a Draft", OFFICE)
    paths = [p for p in (paths or []) if os.path.splitext(p)[1].lower() in OFFICE]
    if not paths:
        return None
    host.go("audit")
    return host.audit_page.add_files(paths)


def submission_check(host, paths=None):
    """Submission Check of the Word files, at once (skqt/quickcheck)."""
    if paths is None:
        paths = _ask(host, "Submission Check of a file", (".docx",))
    if not paths:
        return None
    from . import quickcheck as QC
    return QC.check(host, list(paths))


def install_documents(page):
    """Documents' More gains the two, shown only while a program is open (an effort has them on Drafts)."""
    page.a_check = page.bar.more(CHECK, lambda: check_draft(page.host, selected_docs(page, (".docx", ".xlsx", ".pptx")) or None),
                                 "The selected program documents against the standards. Changes nothing.")
    page.a_submit = page.bar.more(SUBMIT, lambda: submission_check(page.host, selected_docs(page, (".docx",)) or None),
                                  "The selected Word file checked before it goes")
    show_documents(page)


def show_documents(page):
    from . import programsview as PV
    on = PV.is_open(page.host)
    for a in (getattr(page, "a_check", None), getattr(page, "a_submit", None), getattr(page, "b_check", None),
              getattr(page, "b_submit", None)):              # 4.170.0 (DH1): buttons on the row; Documents has no More
        if a is not None:
            a.setVisible(on)
    return on
