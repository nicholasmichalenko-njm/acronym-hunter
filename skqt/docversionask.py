"""Add New Version..., on a document's right-click (4.338.0; step AD-2 of claude/stationkeeper-documents-hub-direction.md, call
c: "Replace the File is a choice inside Add New Version"). One small window says what the new file is: the document's
next version, or the same version with its file replaced. A file edited where it sits can be read again from here too.
Then the file is picked and docstatus.newer_version or docmanage does the work. Rules only; nothing leaves the PC."""
from PySide6.QtWidgets import QButtonGroup, QDialog, QDialogButtonBox, QRadioButton, QVBoxLayout

from . import design as D

TITLE = "Add New Version"


class AddVersion(QDialog):
    def __init__(self, page, d):
        super().__init__(page)
        from . import docstatus as DS
        self.setWindowTitle(TITLE); self.setMinimumWidth(440)
        v = QVBoxLayout(self)
        last = (d.get("versions") or [{}])[-1]
        v.addWidget(D.label(f"{d.get('name') or 'This document'}: what is the new file?", None))
        rows = [("version", "Add it as the next version"),
                ("replace", f"Replace the file of {last.get('label') or 'its last version'}")]
        if DS._edited(page, d):
            rows.append(("again", "Read its file again (it was edited)"))
        self.group = QButtonGroup(self)
        self._keys = {}
        for k, words in rows:
            b = QRadioButton(words)
            self.group.addButton(b); self._keys[b] = k
            v.addWidget(b)
        self.choices()[0].setChecked(True)
        bb = QDialogButtonBox()
        self.go = bb.addButton("Choose File...", QDialogButtonBox.AcceptRole)
        bb.addButton(QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.group.buttonClicked.connect(lambda _b: self.go.setText("Read Again" if self.value() == "again" else "Choose File..."))

    def choices(self):
        return list(self._keys)

    def value(self):
        return self._keys.get(self.group.checkedButton(), "version")


def run(page, d, answer=None, path=None):
    """Ask what the new file is (answer: "version", "replace" or "again", for tests), then do it."""
    from . import docmanage as DM
    from . import docstatus as DS
    if d is None:
        return None
    if answer is None:
        dlg = AddVersion(page, d)
        if dlg.exec() != QDialog.Accepted:
            return None
        answer = dlg.value()
    if answer == "again":
        return DM.read_again(page, d)
    if answer == "replace":
        return DM.replace_file(page, d, path)
    return DS.newer_version(page, d, path)
