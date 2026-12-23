"""Flag a find (4.137.0, step FL1; acrflags keeps them). One small window asks what is wrong: a kind (Spelled out wrong,
Not spelled out at first use, Written another way, Other) and one line. From a right-click on the preview beside The
list and on Head start's page (Flag this place...), and from the draft's findings window of Our drafts (Flag for the
author...). The Flagged filter on The list and Flags (Excel) in its Export menu read them. Rules only (No AI)."""
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFileDialog, QLabel, QLineEdit, QVBoxLayout

import acrflags as FL
import diag
from counted import s as _pl

FLAG = "Flag this place..."
FLAG_DRAFT = "Flag for the author..."


def ask(parent, term, words="", kind=None, note=None, run=True):
    """(kind, note), or None when cancelled. With run False the window is built and returned unshown (tests)."""
    dlg = QDialog(parent); dlg.setWindowTitle(f"Flag {term} here")
    v = QVBoxLayout(dlg)
    if words:
        lab = QLabel(f"...{words[:220]}..."); lab.setWordWrap(True); lab.setStyleSheet("color:gray"); v.addWidget(lab)
    v.addWidget(QLabel("What is wrong here"))
    dlg.kind = QComboBox(); dlg.kind.addItems(list(FL.KINDS)); v.addWidget(dlg.kind)
    if kind in FL.KINDS:
        dlg.kind.setCurrentText(kind)
    dlg.note = QLineEdit(); dlg.note.setPlaceholderText("One line for the author (it goes with the flag)")
    dlg.note.setText(note or ""); v.addWidget(dlg.note)
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText("Flag it")
    bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject); v.addWidget(bb)
    if not run:
        return dlg
    if dlg.exec() != QDialog.Accepted:
        return None
    return dlg.kind.currentText(), dlg.note.text().strip()


def _ws(page):
    return __import__("skqt.programdocpick", fromlist=["x"]).ws_of(getattr(page, "host", None))


def flag_place(page, term, loc, path="", folder="", nth=0, kind=None, note=None):
    """A flag on a place the scan found (a customer document or a scanned file): its words, page and section kept."""
    ws = _ws(page)
    if ws is None:
        page.host.status("Open an effort first: flags are kept with the effort.")
        return None
    words, para, pg = "", None, ""
    if path and path.lower().endswith((".docx", ".docm")):
        try:
            import wordplace as WP
            import wordpages as WPG
            pl = WP.place(path, loc, term, nth)
            if pl:
                words, para = pl["find"], pl["n"]
            pg = WPG.page_label(path, loc, folder, term, nth)
            pg = "" if pg == WPG.NOT_YET else pg
        except Exception:  # noqa: BLE001  the flag is kept with what is known
            diag.swallowed()
    elif "(p." in (loc or ""):
        pg = "page " + loc.split("(p.", 1)[1].split(")")[0]
    if kind is None:
        got = ask(page, term, words)
        if got is None:
            return None
        kind, note = got
    f = FL.add(ws, term, loc, kind, note, words=words, page=pg, para=para)
    if f is not None:
        diag.activity("acronym_flagged", n=FL.KINDS.index(f["kind"]))
        page.host.toast(f"{term} flagged here: {f['kind']}.")
    return f


def on_view(page, path_of, folder=lambda: ""):
    """For a preview (FoundView's on_flag): flags the place it shows, at the find it is on."""
    def go(fv, kind=None, note=None):
        if not fv.locs:
            return None
        loc = fv.locs[fv.k]
        from .whereview import parse_loc
        return flag_place(page, fv.term, loc, path_of(parse_loc(loc)[0]) or "", folder(), max(0, fv.find_k), kind, note)
    return go


def flag_draft(win, f, kind=None, note=None):
    """A flag on a finding in a volume's draft (Our drafts' findings window)."""
    page = win.page
    ws = _ws(page)
    if ws is None or f is None:
        return None
    import os
    where = f"{os.path.basename(win.path)} (para {f.get('para')})"
    if kind is None:
        got = ask(win, f["term"], f.get("where", ""), {"before": FL.KINDS[1]}.get(f.get("kind"), FL.KINDS[0]))
        if got is None:
            return None
        kind, note = got
    import acrfix as AFX                                      # 4.138.0: the heading it sits under, to find its writer
    fl = FL.add(ws, f["term"], where, kind, note, words=f.get("where", ""), para=f.get("para"), file=os.path.basename(win.path),
                volume=getattr(win, "volume", "") or FL.volume_of(ws, win.path) or os.path.splitext(os.path.basename(win.path))[0],
                section=AFX.heading_at(win.path, f.get("para")))
    if fl is not None:
        diag.activity("acronym_flagged", n=FL.KINDS.index(fl["kind"]))
        page.host.toast(f"{f['term']} flagged for the author: {fl['kind']}.")
    return fl


def export(page, path=None):
    """Flags (Excel): every flag in the effort."""
    ws = _ws(page)
    if ws is None:
        return None
    if not FL.flags(ws):
        page.host.status("No flags yet: right-click a find and choose Flag this place...")
        return None
    if path is None:
        import os
        start = os.path.join(os.path.dirname(page.host.out_path("acronym_report")), "Acronym flags.xlsx")
        path, _ = QFileDialog.getSaveFileName(page, "Export the flags", start, "Excel (*.xlsx)")
        if not path:
            return None
    try:
        n = FL.export(ws, path)
    except PermissionError:
        page.host.status("That file is open in Excel. Close it, then export again.")
        return None
    diag.activity("acronym_flags_exported", n=n)
    page.host.toast(f"{n} flag{_pl(n)} exported")
    return path
