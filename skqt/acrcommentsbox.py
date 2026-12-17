"""4.215.0 (CM1): the Include comments box beside Scan again, on the effort's Decide and in the Acronym Finder. One
setting on this PC (acrcomments). Ticking or unticking it runs Scan again at once when there is a scan, so the list,
counts and first use follow the box; with no scan yet it applies to the next one."""
from PySide6.QtWidgets import QCheckBox

import acrcomments as CM
import diag


def box(page_of, again):
    """An Include comments box. page_of(): the AcronymPage it serves; again(): matches that page's last scan again (not
    called when no scan has run, or while one runs)."""
    b = QCheckBox(CM.LABEL)
    b.setObjectName("acr_read_comments")
    b.setToolTip(CM.TIP)
    b.setChecked(CM.reading())
    b.toggled.connect(lambda on: changed(page_of(), again, on))
    return b


def changed(page, again, on):
    CM.set_reading(on)
    if on:
        diag.activity("acronym_include_comments_on")
    else:
        diag.activity("acronym_include_comments_off")
    s = getattr(page, "session", None)
    scanned = bool(s is not None and ((s.last_scan or {}).get("paths") or (s.last_scan or {}).get("folder")))
    if scanned and getattr(page, "worker", None) is None:
        again()
        return "again"
    host = getattr(page, "host", None)
    if host is not None and hasattr(host, "toast"):
        host.toast(("Comments are counted" if on else "Comments are left out") + " from the next scan.")
    return "next"
