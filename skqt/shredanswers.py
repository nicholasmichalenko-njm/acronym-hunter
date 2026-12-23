"""What the customer answered about a piece, in Shred's menu (4.321.0, QA-2): under what the piece is marked as, one line for each reviewed
answer that stays with it. The piece's own words are never changed. The rules: qaanswers.py. Nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

import diag
import qaanswers as QA
from .titlecase import keep


def lines(page, sid):
    try:
        import effortrec as R
        ws = page.host.ws
        return QA.notes(R.Record(ws.root)).get(sid, []) if ws is not None else []
    except Exception:  # noqa: BLE001  the menu still opens
        diag.swallowed()
        return []


def fill(page, f, col, it):
    """f.answers: the labels, [] when nothing was answered about this piece."""
    f.answers = []
    for words in lines(page, it.get("id")):
        w = keep(QLabel(words)); w.setTextFormat(Qt.PlainText); w.setWordWrap(True)
        col.addWidget(w); f.answers.append(w)
    return f.answers
