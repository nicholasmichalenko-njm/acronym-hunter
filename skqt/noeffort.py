"""An effort's page with no effort open (4.60.0; Nicholas 2026-11-23, Layout 1: the menu's entries never come or go
because an effort exists). The entry stays in the menu; its page says in one sentence what it is for and offers the one
way in, Open or create an effort. Overview is not here: with nothing open it shows the ways to start. Only the entry
itself is answered this way; a page under it that works with nothing open (What changed on any two files, Acronyms)
still opens. Text only."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from . import design as D

# menu entry -> the one sentence
SAY = {"library": "Documents holds an effort's files, each marked with what it is used for.",
       "graphics": "Graphics holds an effort's graphics, the customer's and ours.",
       "graphicsreview": "Graphics Review is where an effort's graphics are marked up, talked through and decided, version by version.",   # 4.285.0
       "deliverables": "Deliverables lists everything an effort hands back to the customer, and whether it is ready.",
       "assign": "Shred says what every piece of the customer's documents is, for an effort. To shred one file, drop it "
                 "on the Overview and pick Shred to setup.",
       "matrix": "Matrix shows each requirement of an effort and where our response answers it.",
       "outline": "Outline is the structure of an effort's response.",
       "setups": "Setup makes each author's starting draft for an effort.",
       "authors": "Authors says what each author of an effort has out, what is back and what is late.",
       "drafts": "Drafts reads an effort's drafts back and says where each section stands.",
       "resumes": "Resumes shows what each resume of an effort says under every heading of your blank template.",   # 4.369.0 (RP-1)
       "acronyms": "Acronyms keeps an effort's terms: a head start from the customer's documents, then each draft against the list.",   # 4.114.0
       "redline": "Redlining marks up a customer's document for an effort and exports the copy to send. For a Word file of one PDF "
                  "without an effort, use Make a Word File from a PDF... on the Overview.",
       "finalcheck": "Submission Check checks an effort's volumes before they go. To check one file, use Submission Check "
                     "of a file... on Drafts or on a program's Documents.",   # 4.108.0; 4.158.0 (QT2)
       "stylesheet": "Style Sheet keeps an effort's own editing decisions, read by Copy Review and by Word.",   # 4.229.0 (TE1)
       "styles": "Styles holds an effort's own Word styles. The sets efforts start from are under Template Sets.",       # 4.333.0 (TS-2)
       "prodstd": "Formatting is what the customer requires and what an effort uses. The sets efforts start from are under Template Sets.",
       "designs": "Quick Parts holds an effort's covers, pages and parts for Word. The sets efforts start from are under Template Sets.",
       "activity": "Effort Activity lists everything that happened in an effort, by day."}
BUTTON = "Open or create an effort"
FROM_MENU = ("styles", "prodstd", "designs")     # reached another way with nothing open, these show the first Global set
ON = True        # a test of a page itself, with nothing open, turns this off


class NoEffortPage(QWidget):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("page")
        self.host, self.entry = host, ""
        v = QVBoxLayout(self); v.setAlignment(Qt.AlignCenter); v.setSpacing(D.SPACE["m"])
        self.title = D.label("No effort is open", "title", wrap=False); self.title.setAlignment(Qt.AlignCenter); v.addWidget(self.title)
        self.say = D.label("", "muted"); self.say.setAlignment(Qt.AlignCenter); self.say.setFixedWidth(460); v.addWidget(self.say, 0, Qt.AlignCenter)
        self.btn = D.button(BUTTON, "primary", lambda: self.host.go("efforts")); v.addWidget(self.btn, 0, Qt.AlignCenter)

    def show_for(self, entry):
        self.entry = entry
        self.say.setText(SAY[entry])
        self.say.setMinimumHeight(self.say.heightForWidth(460) + 4)
        return self


def wanted(host, entry, menu=False):
    """This entry's page is the no-effort page now: nothing is open and the entry works on an effort."""
    return ON and host.ws is None and entry in SAY and (menu or entry not in FROM_MENU)
