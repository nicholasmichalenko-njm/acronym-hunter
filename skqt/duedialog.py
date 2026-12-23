"""The customer's due date, set or confirmed from the Overview box (4.24.0; its own module in 4.312.0, UF-1 G3). The
window opens on the effort's date, or on the date read from the customer's documents, with the customer's sentence, so
one click confirms it. When the documents now give another date, the window offers it. Plain Qt; no AI."""
from PySide6.QtCore import QDate, QTime
from PySide6.QtWidgets import QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QTimeEdit

import duedate as DD
import effortrec as R
from . import design as D


class DueDialog(QDialog):
    def __init__(self, banner):
        super().__init__(banner)
        self.setWindowTitle("The customer's due date")
        self.due = dd = DD.of(R.Record(banner.host.ws.root))
        self.zone_key, self._answer = None, None
        f = QFormLayout(self)
        self.date = QDateEdit(); self.date.setCalendarPopup(True); self.date.setDisplayFormat("MMM d, yyyy")
        self.time = QTimeEdit(); self.time.setDisplayFormat("h:mm AP")
        self.date.setDate(QDate.currentDate())
        self._put(dd.iso)
        if dd.read:
            self.zone_key = dd.zone_key
        row = QHBoxLayout(); row.addWidget(self.date); row.addWidget(self.time); row.addStretch(1)
        f.addRow("Due", row)
        f.addRow("", D.label("The official deadline, in the submission's time zone (Edit details sets the zone).", "muted"))
        self.said = D.label("", None)
        self.use = D.button("", None, self.use_now, "Put the date the customer's documents give now in the boxes above")
        if dd.read or dd.now_iso:
            self.said.setText(f"{dd.doc}: \u201c{dd.sentence}\u201d")
            f.addRow("Read from", self.said)
        if dd.now_iso:
            self.use.setText(f"Use {dd.now_words}")
            f.addRow("", self.use)
        self.use.setVisible(bool(dd.now_iso))
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.save = bb.button(QDialogButtonBox.Save)
        if dd.read:
            self.save.setText("Confirm the date")
        else:
            bb.addButton("No due date yet", QDialogButtonBox.ResetRole).clicked.connect(self.clear)
        self.bb, self.banner = bb, banner
        bb.accepted.connect(self.accept); bb.rejected.connect(self.reject); f.addRow(bb)

    def _put(self, iso):
        d = R.parse_date(iso[:10]) if iso else None
        if d:
            self.date.setDate(QDate(d.year, d.month, d.day))
        hm = iso[11:16] if len(iso) > 15 else "14:00"
        self.time.setTime(QTime(int(hm[:2]), int(hm[3:5])))

    def use_now(self):
        self._put(self.due.now_iso)
        self.zone_key = self.due._replace(zone=self.due.now_zone).zone_key or None

    def clear(self):
        self._answer = ""
        self.accept()

    def answer(self):
        """What to save: the date and time, and the customer's zone when the date came from their documents."""
        v = {"due": self._answer if self._answer is not None else
             self.date.date().toPython().isoformat() + "T" + self.time.time().toString("HH:mm")}
        if v["due"] and self.zone_key:
            v["zone_key"] = self.zone_key
        return v

    def confirm(self):
        """Keep what the window holds. Returns True when it was saved."""
        return self.banner.save_details(self.answer())
