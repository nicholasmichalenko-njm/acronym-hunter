"""Quick tools > Submission Check on one file keeps its work (4.108.0; the Quick tools row of
claude/stationkeeper-direction-for-build-sessions.md, sixth release; To confirm 4 of
claude/stationkeeper-submission-check-one-report-direction-2026-11-25.md). Before, the Quick tools card opened Acronyms in
the volumes, greyed out with no effort open, and the menu's Submission Check showed the page that says no effort is open.
Now the tool takes the Word file you will submit and checks it at once, asking nothing, in a home:
- an effort is open: the file joins that effort's volumes, and its whole report is made, as Check now makes it;
- quick work is open that already holds this very file as a volume: in that work;
- otherwise (nothing open, a program, other quick work): kept under the file's own name as quick work (quickhomes), with
  "Kept in: <name>" across the page and Move to an effort... beside it. There the report shows only what the file alone
  can tell (skqt/finalcheckpage, finalcheck one_file).
The Word file is only read: it is a volume by its path, as every Submission Check volume is, and it is not added to
Documents or copied (as 4.107.0 does with our own Word file). The volume, its PDF, its pages that do not count and the last
report are in the home's settings, so a move into a new effort carries them in the effort package; a move into an effort
that exists lays them in (quickcarry.lay_checks). Rules only (No AI); nothing leaves the PC."""
import os

import diag


def _key(p):
    return os.path.normcase(os.path.abspath(p))


def home_for(host, paths):
    """The home the tool works in, opened when it has to be made. Returns its name, or '' (the status line says why)."""
    import programs as PG
    import quickhomes as QH
    from . import quickview as QV
    h = host
    here = h.effort_name if h.ws is not None else ""
    if here and not PG.is_program(h.efforts, here):
        if not QH.is_quick(h.efforts, here):
            return here                                   # an effort: the file joins its volumes
        have = {_key(p) for p in (h.ws.get("submission_volumes", []) or [])}
        if all(_key(p) in have for p in paths):
            return here                                   # quick work that already holds these files
    if not QV.start(h, paths):
        return ""
    h.status(QH.kept_line(h.effort_name))
    return h.effort_name


def check(host, paths):
    """Each Word file a volume of a home, then the report made at once. Returns the reports, or None with no home."""
    h = host
    paths = [p for p in (paths or []) if p.lower().endswith(".docx")]
    if not paths:
        h.status("The Submission Check reads Word files (.docx).")
        return None
    if not home_for(h, paths):
        return None
    fp = h.finalcheck_page
    try:
        fp.add_volumes(paths)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    h.go("finalcheck")
    out = fp.check()
    diag.activity("quick_check_made", n=len(paths))
    return out
