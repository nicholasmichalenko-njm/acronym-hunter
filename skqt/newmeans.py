"""4.289.0 (open item 228): the meanings offered on the card for words the scan never found.

His words 2026-12-21 16:46 MT: "I just want it to grab pg, populate the term with exactly what it read in my selection box
and, if it exists, offer the suggested meanings". Under Definition: the meanings this effort already has for the term
(acrsuggest), else those this PC's ticked acronym databases hold (acrdbs, Include rows, the term written exactly), each a
button that fills Definition. Nothing is picked for him. They follow the Term box as it is changed."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QPushButton, QWidget

import diag
from . import design as D

MAX = 8


def meanings(session, term):
    """[(meaning, where)] for the term: this effort's suggestions first, else the acronym databases this PC reads."""
    import acrsuggest as AS
    term = " ".join(str(term or "").split())
    if not term:
        return []
    known = (getattr(session, "results", None) or {}).get(term)
    out = [(g["definition"], g.get("why") or "In this effort") for g in (AS.suggestions(known) if known else [])]
    if out:
        return out[:MAX]
    try:
        import acrdbs
        import app_gui as A
        want, seen = A.fold(term), set()
        for r in acrdbs.raw_rows():
            d = A.db_row(r)
            dfn = " ".join(str(d.get("Definition") or "").split())
            if (A.fold(str(d.get("Term") or "").strip()) != want or (d.get("Action") or "Include").capitalize() == "Exclude"
                    or not dfn or dfn.startswith("[") or dfn.casefold() in seen):
                continue
            seen.add(dfn.casefold())
            out.append((dfn, "In your acronym database"))
    except Exception:  # noqa: BLE001  a database open in Excel or unreadable: nothing offered, the card still works
        diag.swallowed()
    return out[:MAX]


def attach(f, v, session):
    """The row of meanings under Definition (f.means_box); filled now and again after the Term box changes."""
    from .adaptive import FlowLayout
    f.means_box = QWidget()
    row = FlowLayout(f.means_box); row.setContentsMargins(0, 0, 0, 0); row.setSpacing(D.SPACE["s"])
    v.addWidget(f.means_box)

    def fill():
        try:
            while row.count():
                it = row.takeAt(0)
                if it is not None and it.widget() is not None:
                    it.widget().deleteLater()
            got = meanings(session, f.term.text())
            for dfn, where in got:
                b = QPushButton(dfn); b.setFlat(True); b.setProperty("sk_case", "keep"); b.setToolTip(f"{where}. Click to use it as the definition.")
                b.clicked.connect(lambda _c=False, t=dfn: (f.dfn.setText(t), f.dfn.setFocus()))
                row.addWidget(b)
            f.means_box.setVisible(bool(got))
            if got:
                f.dfn.setPlaceholderText("Pick a meaning below, or type one")
        except RuntimeError:                                 # the card was closed meanwhile
            return
    timer = QTimer(f.means_box, singleShot=True, interval=250, timeout=fill)
    f.term.textChanged.connect(lambda _t: timer.start())
    fill()
    return f.means_box
