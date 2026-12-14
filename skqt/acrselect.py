"""Acronyms > Decide, the empty page's way in (4.187.7). Nicholas, 2026-12-14 10:55 MT: "Upon going to the acronyms menu
page, it shouldn't start with Read again. It should be select a file and another button for add a file".

The empty Decide page has two buttons: Select a file... (main) lists the effort's own documents (the customer's, then
our drafts, as Documents holds them) to tick and read; Add a file... picks a file on this PC, as the bar's does.

files(page) -> [(kind, name, path)]: kind "Customer" or "Draft" (a draft's name is its volume)
read(page, picked) -> what the reading started: the customer's files are read with the files read before, each draft
    picked is read as a draft (First use and Changes keep its reading)
choose(page, run=True) -> the dialog; run False (tests) leaves it open as page._select_dialog
Plain Qt; rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QVBoxLayout

import diag
from . import design as D

CUSTOMER, DRAFT = "Customer", "Draft"


def files(page):
    import draftvols as DV
    ws = getattr(page.host, "ws", None)
    fp = getattr(page.host, "draftacr_page", None)
    try:
        drafts = [(DRAFT, r["volume"], r["file"]) for r in DV.drafts(ws, fp.M() if fp is not None else None) if r.get("file")]
    except Exception:  # noqa: BLE001  the customer's documents can still be picked
        diag.swallowed(); drafts = []
    ours = {os.path.normcase(p) for _k, _n, p in drafts}
    cust = [(CUSTOMER, os.path.basename(p), p) for p in page.customer_paths() if os.path.normcase(p) not in ours]
    return cust + drafts


def read(page, picked):
    cust = [p for k, _n, p in picked if k == CUSTOMER]
    vols = [n for k, n, _p in picked if k == DRAFT]
    diag.activity("acronym_select_files", customer=len(cust), drafts=len(vols))
    if cust:
        from . import acrextras as AX
        w = AX.read_more(page, cust, "same")
        if w is not None and vols:                       # the drafts follow the customer's files, as Read again does
            page._select_after = vols
            w.finished_ok.connect(page._after_read.scanned)
        return w
    fp = getattr(page.host, "draftacr_page", None)
    if vols and fp is not None:
        from . import acrdecidetab as DT
        rows = fp.check(only=vols)
        DT.show_left(page)
        return rows
    return None


def choose(page, run=True):
    got = files(page)
    if not got:
        page.host.status("No documents in this effort yet: Add a file..., or add them on Documents.")
        return None
    dlg = QDialog(page); dlg.setWindowTitle("Select a file")
    v = QVBoxLayout(dlg)
    v.addWidget(D.label("Tick the effort's documents to read. Every acronym, abbreviation, unit and symbol found comes "
                        "to Decide.", "muted"))
    boxes = []
    for kind in (CUSTOMER, DRAFT):
        rows = [g for g in got if g[0] == kind]
        if rows:
            v.addWidget(D.label("The customer's documents" if kind == CUSTOMER else "Our drafts", "label"))
        for g in rows:
            cb = QCheckBox(g[1] if kind == CUSTOMER else f"{g[1]} ({os.path.basename(g[2])})")
            cb.setToolTip(g[2]); v.addWidget(cb); boxes.append((cb, g))
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.button(QDialogButtonBox.Ok).setText("Read")
    bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject); v.addWidget(bb)
    page._select_dialog, page._select_boxes = dlg, boxes
    if not run or dlg.exec() != QDialog.Accepted:
        return None
    picked = [g for cb, g in boxes if cb.isChecked()]
    return read(page, picked) if picked else None
