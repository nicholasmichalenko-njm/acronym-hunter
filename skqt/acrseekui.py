"""Search the documents for what is typed (4.168.3, SR1; Nicholas 2026-12-09 12:48 MT: "It should search the results
and have a separate option to search the doc for that specific thing typed. Case sensitive").

install(page, row) puts Search the documents beside the page's search box. The box narrows the found results
(acrseek.match: the term exactly as typed, a definition either way). The button finds every passage of the files read
that holds exactly what is typed (acrseek.places) and opens them in the preview, stepped through as uses
(acruses: "3 of 12: file, section, p. 17"). Nothing found says so on the status line. Plain Qt; no AI."""
from PySide6.QtWidgets import QDialog, QVBoxLayout

import acrseek as SK
import diag
from . import design as D

BUTTON = "Search the documents"


def install(page, row):
    page.b_seek = D.button(BUTTON, None, lambda: search(page),
                           "Every place the files read hold exactly what is typed in the box, capitals counting (typed text; "
                           "words inside pictures are not searched)")
    page.b_seek.setEnabled(False)
    page.f_search.textChanged.connect(lambda t: page.b_seek.setEnabled(bool(t.strip()) and page.session is not None))
    page.f_search.returnPressed.connect(lambda: None)
    row.addWidget(page.b_seek)
    return page.b_seek


def search(page, text=None, run=True):
    """Returns the dialog with the places (dlg.view the preview, dlg.hits, dlg.said), or None when nothing is found."""
    s = page.session
    q = " ".join((page.f_search.text() if text is None else text).split())
    if s is None or not q:
        return None
    hits = SK.places(s, q)
    said = SK.said(hits, q)
    diag.activity("acronym_documents_searched", n=len(hits))
    if not hits:
        page.host.status(said)
        page.seek_said = said
        return None
    from .foundview import FoundView
    from . import acruses as US
    dlg = QDialog(page); dlg.setWindowTitle(f"Where {q} is written"); dlg.resize(1200, 820)
    v = QVBoxLayout(dlg)
    dlg.hits, dlg.said = hits, said
    v.addWidget(D.label(said, "muted"))
    copies = lambda: __import__("skqt.acrcard", fromlist=["x"]).copies_dir(page)
    dlg.view = US.install(FoundView(q, SK.locs(hits), page.path_of, big=True, copies=copies), page.path_of, copies)
    v.addWidget(dlg.view, 1)
    page.seek_said = said
    if run:
        dlg.exec()
    return dlg
