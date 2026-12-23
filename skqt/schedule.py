"""Schedule (4.326.0, OS-1; claude/stationkeeper-overview-direction.md, "Overview's tabs, and the customer as a
profile"): one tab of the Overview for Calendar, Tasks and Meetings, with a switch above the page. Each keeps its own
page and key, so a link to a late task or a meeting opens straight on it; the tab itself opens on the one last used on
this PC (call a).

Switch(host): show_for(step) shows it on the three pages and nowhere else; last() is the page the tab opens."""
from PySide6.QtWidgets import QFrame, QHBoxLayout

from . import design as D
from .viewswitch import switch

VIEWS = (("calendar", "Calendar"), ("tasks", "Tasks"), ("meetings", "Meetings"))
KEYS = tuple(k for k, _w in VIEWS)
VIEW_KEY = "schedule_view"                               # the person's own setting


class Switch(QFrame):
    def __init__(self, host):
        super().__init__()
        self.host = host
        h = QHBoxLayout(self); h.setContentsMargins(D.SPACE["xl"], D.SPACE["m"], D.SPACE["xl"], 0)
        self.btns, seg = switch(self, VIEWS, KEYS[0], host.go)
        h.addWidget(seg); h.addStretch(1)
        self.setVisible(False)

    def last(self):
        """The view last used, or the calendar while that one is not this person's to open."""
        from .modes import settings
        k = (settings() or {}).get(VIEW_KEY)
        return k if k in KEYS and self.host.blocked(k) is None else KEYS[0]

    def show_for(self, step):
        on = step in KEYS
        self.setVisible(on)
        if not on:
            return
        self.btns[step].setChecked(True)
        from .modes import save, settings
        if (settings() or {}).get(VIEW_KEY) != step and self.host.blocked(step) is None:
            save(**{VIEW_KEY: step})
