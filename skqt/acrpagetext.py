"""The typed text of a page on Decide (moved out of acrpageview in 4.213.0 to keep that file under 800 lines): every
find is a link (a passage of a Word, PowerPoint or Excel file). Plain Qt; no AI."""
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
