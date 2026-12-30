"""Pick a folder of documents (4.376.0, step SF-2; Nicholas 2026-12-30: "I want to be able to select folders that contain
folders and files to upload"). The one place the window for it opens, for Add Documents and Start an Effort."""
import os

from PySide6.QtWidgets import QFileDialog

import diag

KEY = "docs_folder"
FILES = ("Documents (*.docx *.pdf *.pptx *.xlsx *.txt *.doc *.xls *.ppt *.png *.jpg *.jpeg *.tif *.tiff *.bmp *.gif *.webp)"
         ";;Every file (*)")
_last = {KEY: ""}


def ask(parent, start=""):
    """The folder picked, in a list ([] for none). It opens where the last one was picked."""
    got = QFileDialog.getExistingDirectory(parent, "Add a Folder and Everything in It", start or _last[KEY])
    if not got:
        return []
    _last[KEY] = os.path.dirname(os.path.normpath(got))
    diag.activity("docs_folder_picked")
    return [os.path.normpath(got)]


def ask_files(parent):
    got, _f = QFileDialog.getOpenFileNames(parent, "Add Files", _last[KEY], FILES)
    if got:
        _last[KEY] = os.path.dirname(got[0])
    return [os.path.normpath(p) for p in got]
