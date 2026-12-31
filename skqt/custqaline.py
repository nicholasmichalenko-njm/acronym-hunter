"""The line for the customer questions (4.320.0, QA-1; his card 2026-12-23 "A deliverable, with its own line on top"): on top of the
Overview and above the Deliverables board. It stands out while someone here has something to do, and is one quiet line
while the customer has them. What it says: custqaset.py. Nothing leaves the PC.

QuestionsLine(host): fill(state) shows it, or hides it when there is nothing to show; read(host, rec, ...) works the state out."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel

import custqaset as S
import diag
from . import design as D
from .titlecase import keep


def read(host, rec, today=None, state=None):
    """The state for this effort, or None: nothing to show, or a role that does not open Customer Q&A."""
    import effortstate as ES
    import roleaccess as RA
    try:
        if rec is None or not RA.allowed(host.profile()[0], "custqa"):
            return None
        M = host.review.M if getattr(host, "review", None) is not None else None
        due = (state or ES.State(host.ws, host.effort_path, M, rec=rec)).questions_due(today)
        from . import custqaanswers as CA                 # 4.321.0 (QA-2): a Q&A file nobody read yet
        from . import custqamarks as MK                   # 4.322.0 (QA-3): amendments to check marked requirements against
        s = S.state(rec, due["date"] if due else None, today, files=len(CA.files(host, rec)), amended=MK.due(host, rec))
        return s if s["show"] else None
    except Exception:  # noqa: BLE001  the page still opens
        diag.swallowed()
        return None


class QuestionsLine(QFrame):
    def __init__(self, host):
        super().__init__()
        self.loud = False
        self.setObjectName("questionsLine")
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["m"], 6, D.SPACE["s"], 6); h.setSpacing(D.SPACE["s"])
        self.name = QLabel(S.NAME); h.addWidget(self.name)
        self.says = keep(QLabel("")); self.says.setWordWrap(True); h.addWidget(self.says, 1)
        self.says.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        self.says.linkActivated.connect(self.open_part)
        self.host, self.to, self.words = host, "ours", ""
        self.btn = D.button("Open", "ghost", self.open, "Open Customer Q&A"); h.addWidget(self.btn)
        self.btn.setAccessibleName(f"Open {S.NAME}")
        self.hide()

    def open(self):
        """Customer Q&A, on the view with the work: the answers once they are in."""
        self.host.go("custqa")
        self.host.custqa_page.view(self.to)

    def open_part(self, part):
        """4.378.0 (D103, 5): each part of the line opens its own list: the answers to review, or the amendment checks."""
        self.host.go("custqa")
        self.host.custqa_page.view("answers")
        self.host.custqa_page.answers.show_only(part)

    def text(self):
        return f"{self.name.text()}: {self.words}"

    def fill(self, s):
        self.setVisible(bool(s))
        if not s:
            return
        self.loud, self.to = s["loud"], "answers" if s.get("answers") else "ours"
        self.words = says = s["says"]
        text = html.escape(says)
        for words, part in s.get("parts") or ():
            text = text.replace(html.escape(words), f'<a href="{part}">{html.escape(words)}</a>', 1)
        self.says.setTextFormat(Qt.RichText); self.says.setText(text)
        loud = self.loud
        D.themed(self, lambda t: f"QFrame#questionsLine{{background:{t['accent_soft'] if loud else 'transparent'};border:none;"
                                 f"border-left:4px solid {t['accent'] if loud else t['border']};border-radius:4px;}}")
        D.themed(self.name, lambda t: f"color:{t['text'] if loud else t['muted']};font-weight:600;background:transparent")
        D.themed(self.says, lambda t: f"color:{t['text'] if loud else t['muted']};background:transparent")
