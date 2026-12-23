"""This week, on All cards (3.96.0): the week's dates with each meeting's notes. The six step cards and Your next step that stood
above it gave way to the board "Where things stand" on the Overview (4.302.0). Nothing leaves the PC."""
import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

import diag
from . import design as D


class PathMap(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.host = page.host
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0)
        self.week = D.Card("This week", "")
        self.week_box = QVBoxLayout(); self.week_box.setSpacing(4); self.week.body.addLayout(self.week_box)
        v.addWidget(self.week)

    def refresh(self):
        self.setVisible(self.host.ws is not None)
        return self.fill_week() if self.host.ws is not None else None

    def fill_week(self, today=None):
        while self.week_box.count():
            it = self.week_box.takeAt(0)
            if it.widget() is not None:
                it.widget().setParent(None)
            elif it.layout() is not None:
                while it.layout().count():
                    x = it.layout().takeAt(0)
                    if x.widget() is not None:
                        x.widget().setParent(None)
        today = today or datetime.date.today()
        rows = []
        try:
            st = self.page.state
            cal = st.calendar(first=today, last=today + datetime.timedelta(days=6), mine=self.page.my_zone_key(), who="",
                              stages=self.page._stages_on()) if st is not None else {}
            for d in sorted(cal):
                for _k, text in cal[d]:
                    rows.append((d, text, None))
            rec = self.page.rec
            for e in (rec.data.get("events", []) if rec is not None else []):
                try:
                    d = datetime.date.fromisoformat(e["date"])
                except (KeyError, ValueError):
                    continue
                if today <= d <= today + datetime.timedelta(days=6):
                    rows = [r for r in rows if not (r[0] == d and e["title"] in r[1])]
                    rows.append((d, e["title"], e["id"]))
        except Exception:  # noqa: BLE001
            diag.swallowed()
        rows.sort(key=lambda r: r[0])
        if not rows:
            self.week_box.addWidget(D.label("Nothing on the calendar this week.", "muted"))
        from . import meetnotes as MN
        for d, text, eid in rows[:8]:
            r = QHBoxLayout(); r.setSpacing(D.SPACE["s"])
            day = "Today" if d == today else d.strftime("%a") if (d - today).days < 7 else d.strftime("%b %d")
            lab = D.label(day, "faint", wrap=False); lab.setFixedWidth(56); r.addWidget(lab, 0, Qt.AlignTop)
            r.addWidget(D.label(text, None), 1)
            if eid:
                r.addWidget(D.button(MN.mark(self.page.rec, eid) or "Notes", "ghost",
                                     lambda _=False, i=eid: MN.open_notes(self.page, self.page.rec, i)), 0, Qt.AlignTop)
            self.week_box.addLayout(r)
        self.week.title.setToolTip("Deliverables, the Effort Record and Meetings are tabs of this page.")   # 4.242.0 (LF3)
        return rows
