"""The typed text of a page on Decide (moved out of acrpageview in 4.213.0 to keep that file under 800 lines): every
find is a link (a passage of a Word, PowerPoint or Excel file). Plain Qt; no AI."""
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTextBrowser


class PageText(QTextBrowser):
    """Typed text with every find as a link (a passage of a Word, PowerPoint or Excel file)."""
    on_blank = None

    def wheelEvent(self, e):
        super().wheelEvent(e)
        e.accept()

    def mouseReleaseEvent(self, e):
        """SF18 (4.168.1; his words 2026-12-09: "Clicking on the page or graphic without selecting a.candidate, selecting
        text or dragging a box around something should make the selection menunpop up disappear")."""
        super().mouseReleaseEvent(e)
        if (e.button() == Qt.LeftButton and not self.textCursor().hasSelection() and not self.anchorAt(e.position().toPoint())
                and self.on_blank is not None):
            self.on_blank()

    # ------------------------------------------------ 4.383.0 (D10): the rest of a longer term, round a part still to decide
    def rest(self, i, words):
        """The longer term's other letters: underlined, and a click on them selects the part (it closed the card before)."""
        return f"<a href='f:{i}' style='text-decoration:underline;color:#1F5FAD'>{html.escape(words)}</a>" if words else ""

    def before(self, op, i, text, k):
        """The words from k to find i, with the start of the longer term it sits in."""
        x = op.items[i]
        a, whole = x["span"][0], x.get("whole")
        at = min(a, max(k, whole["span"][0])) if whole is not None and op.kind(x) != "not" else a
        return html.escape(text[k:at]) + self.rest(i, text[at:a])

    def part_of(self, op, pt):
        """A click inside a longer term, beside its part: the parts there that are still to decide, first to last."""
        def inside(b):
            return b and b[0] - 3 <= pt.x() <= b[2] + 3 and b[1] - 3 <= pt.y() <= b[3] + 3
        return [i for i, x in enumerate(op.items) if x.get("whole") is not None and op.visible(i) and inside(x["whole"].get("box"))]
