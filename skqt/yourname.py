"""Your Name (4.378.0, D105; his card pick 2026-12-31: "In Settings, asked once"): the first time a name is needed on a PC
that has none, the app asks for it, once; Settings > General > Your Name shows it and changes it.

    ask(host, answer=None)      asks when none is set and it never asked; returns the name set, or ""
    card(host)                  Settings' card
    keep(host, name)            keeps a name on this PC (the menu follows the role that person has)

Yours alone, on this PC. Plain Qt; nothing leaves the PC."""
import os

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QInputDialog

import myname
from . import design as D, modes

ASKED = "my_name_asked"


def _names(host):
    """The names offered: the open effort's, else everyone's on the author list."""
    got = list(host.people()) if getattr(host, "ws", None) is not None else []
    if not got:
        try:
            got = list(host.authors.names())
        except Exception:  # noqa: BLE001  no list yet: the name is typed
            got = []
    return got


def keep(host, name):
    name = " ".join((name or "").split())
    modes.save(my_name=name)
    if hasattr(host, "refresh_access"):
        host.refresh_access()
    return name


def ask(host, answer=None):
    """answer (tests): the name typed, "" for Not Now."""
    st = modes.settings()
    now = " ".join(str(st.get("my_name") or "").split())
    if now or st.get(ASKED) or (answer is None and os.environ.get("AH_TEST")):
        return now
    if answer is None:
        answer, ok = QInputDialog.getItem(host, "Your name", "Your name goes with what you add and change, so others know who did it. "
                                          "It is kept on this PC;\nchange it in Settings > General. Your name:", [""] + _names(host), 0, True)
        answer = answer if ok else ""
    modes.save(**{ASKED: True})
    return keep(host, answer) if (answer or "").strip() else ""


class NameCard(D.Card):
    def __init__(self, host):
        super().__init__("Your name", "It goes with what you add and change, and it is how the app knows your work and your role. Yours alone, on this PC.")
        self.host = host
        row = QHBoxLayout(); self.body.addLayout(row)
        self.name = QComboBox(); self.name.setEditable(True); self.name.setMinimumWidth(260)
        self.name.setAccessibleName("Your name")
        self.name.lineEdit().setPlaceholderText("First and last name")
        self.name.lineEdit().returnPressed.connect(self.save)
        row.addWidget(self.name)
        self.btn = D.button("Save", "primary", lambda: self.save(), "Keep this name on this PC"); row.addWidget(self.btn); row.addStretch(1)
        self.note = self.add(D.label("", "muted")); self.note.setWordWrap(True)
        self.fill()

    def fill(self):
        now = " ".join(str(modes.settings().get("my_name") or "").split())
        self.name.blockSignals(True)
        self.name.clear(); self.name.addItems([""] + _names(self.host)); self.name.setCurrentText(now)
        self.name.blockSignals(False)
        self.note.setText("" if now else f"No name is set, so the Windows login is written: {myname.who()}.")
        self.note.setVisible(not now)

    def save(self):
        got = keep(self.host, self.name.currentText())
        self.fill()
        self.host.status(f"Your name is {got}." if got else "Your name was taken off. The Windows login is written instead.")
        return got


def card(host):
    return NameCard(host)
