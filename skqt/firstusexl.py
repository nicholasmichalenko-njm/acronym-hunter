"""First use (Excel)... in Export the list... (4.196.0, FU3; claude/stationkeeper-acronyms-direction.md, "First use:
...", design 7; his answer FUD4 of 2026-12-14 20:54 MT, "One workbook, two tabs"). Each volume's newest draft is read
as First use reads it, from the volume's start, and written to one workbook: Acronyms and Units and symbols
(firstuseexport). The drafts are only read. Rules only (No AI); nothing leaves the PC."""
import os

from PySide6.QtWidgets import QFileDialog

import diag
from counted import s as _pl

LABEL = "First use (Excel)..."
TIP = "One workbook: each acronym's first use in each volume's draft, and the units and symbols found"


def volumes(host):
    """[(volume, draft, start words, body-use number)] for each volume with a draft (FT-A: the number)."""
    import draftvols as DV
    import firstusestart as FS
    ws = getattr(host, "ws", None)
    if ws is None:
        return []
    R = getattr(host, "review", None)
    return [(d["volume"], d["file"], FS.get(ws, d["volume"]), FS.need(ws, d["volume"])) for d in DV.drafts(ws, R.M if R is not None else None) if d.get("file")]


def export(page, path=None):
    host = page.host
    ws = getattr(host, "ws", None)
    ap = getattr(host, "acronym_page", None)
    s = getattr(ap, "session", None) if ap is not None else None
    if ws is None or s is None:
        host.status("Open an effort first.")
        return None
    vols = volumes(host)
    if not vols:
        host.status("No drafts to read yet: a draft is a Word file on Documents with the type Draft.")
        return None
    if path is None:
        start = os.path.join(os.path.dirname(host.out_path("acronym_report")), "First use.xlsx")
        path, _ = QFileDialog.getSaveFileName(page, "Export first use", start, "Excel (*.xlsx)")
        if not path:
            return None
    import acrpages as AP
    import firstuseexport as X
    import firstusefix as FX
    from .acrlayout import list_entries
    rows = getattr(getattr(s, "effort", None), "rows", {}) or {}
    entries = list_entries(s)
    types = {t: (AP.type_of(s.results.get(t) or {}) or str((rows.get(t) or {}).get("Type", "") or "")) for t, _d in entries}
    try:
        acr, units = X.build(vols, entries, types, lambda v: FX.answers(ws, v))
        n = X.write(path, acr, units)
    except PermissionError:
        host.status("That file is open in Excel. Close it, then export again.")
        return None
    except Exception as e:  # noqa: BLE001  a draft that does not read as Word
        diag.swallowed()
        host.status(f"First use (Excel) was not written: {e}")
        return None
    diag.activity("first_use_exported", n=n[0])
    host.toast(f"{n[0]} acronym row{_pl(n[0])} and {n[1]} unit or symbol row{_pl(n[1])} from {len(vols)} draft{_pl(len(vols))}, in {os.path.basename(path)}")
    return path
