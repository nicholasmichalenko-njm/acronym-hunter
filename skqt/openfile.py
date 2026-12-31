"""Open a file in its own program (4.378.0, D45). Windows opens a file with whatever it is set to use, and on his PC that is
Notepad for Word files: a Word file goes to Word itself, everything else to Windows as before. A template opens as Windows
opens one, a new document made from it. A test run opens nothing. Nothing leaves the PC."""
import os

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

import wordedit as WE

WORD = (".docx", ".docm", ".doc", ".rtf", ".dotx", ".dotm", ".dot")


def open_file(path):
    """The path, or "" when there is none."""
    if not path:
        return ""
    if not os.environ.get("AH_TEST") and not (path.lower().endswith(WORD) and WE.open_in_word(path)):
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))
    return path
