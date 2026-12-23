"""Send to the trainer (TL3, 4.274.0; his card 5 of 2026-12-21 09:11 MT, "Send button on the library page"): the one file
for the person who trains the reader, made from the Training library page's More. It is the .sktrain file Send training
data... in Settings made (trainpack), with the efforts' fixes made in the moment (TR0) and now the Training library's
lines not in an effort; Settings no longer has the button. Never in SCIF-ready (the SCIF build leaves this module out).
Rules only; nothing leaves the PC except the file the person saves to the approved folder."""
import os, re

from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QVBoxLayout

import diag
from . import design as D
from counted import s as _pl


def _helper(host):
    from trainpack import TrainingGather
    from .settingspage import _TrainingHelper
    cls = type("TrainingHelper", (_TrainingHelper, TrainingGather), {})
    return cls(host.efforts, host.review.M if host.review is not None else None)


def gather(page, areas, everything, text):
    import app_gui
    import trainpack as TP
    return TP.gather(config_dir=app_gui.CONFIG_DIR, **_helper(page.host).tp_args(areas, everything, text))


def send(page, out=None, areas=None, everything=False, text=False, acknowledged=None):
    """Save the training data file. With out and acknowledged (tests) it saves at once. Never in SCIF-ready; efforts above
    CUI or of unknown sensitivity are left out, and the dialog says which (page.tp_left_out)."""
    import app_gui
    import secure
    if secure.ACTIVE or not __import__("scifbuild").has("trainpack"):
        page.host.status("SCIF-ready: Stationkeeper keeps no training data and sends none.")
        return None
    import trainpack as TP
    hp = _helper(page.host)
    hp.tp_args()
    left = list(getattr(hp, "tp_left_out", []))
    page.tp_left_out = left
    if out is None or acknowledged is None:
        dlg = QDialog(page); dlg.setWindowTitle("Send to the trainer"); dlg.setMinimumWidth(640)
        v = QVBoxLayout(dlg)
        v.addWidget(D.label("What this PC taught, in one file for the person who trains the reader. The next reader they "
                            "share brings it back to everyone.", "muted"))
        boxes = {}
        for a, title in TP.AREAS:
            cb = QCheckBox(title); cb.setChecked(True); boxes[a] = cb; v.addWidget(cb)
        ev = QCheckBox("Everything, not only what is new since the last send"); v.addWidget(ev)
        tv = QCheckBox("Include the piece text (RFP pieces and section titles)"); v.addWidget(tv)
        v.addWidget(D.label("Left out always: customer information, team names, file paths, user and PC names.", "muted"))
        if left:
            v.addWidget(D.label(f"Also left out: {len(left)} effort{_pl(len(left))} marked above CUI or with no sensitivity set "
                                "(set it in Effort Home > Edit details): " + ", ".join(left[:6]) + (" ..." if len(left) > 6 else ""), "muted"))
        warn = D.label(TP.WARNING); t = D.tokens()
        warn.setStyleSheet(f"background:{t['warn_soft']};color:{t['warn']};border-radius:6px;padding:8px;")
        v.addWidget(warn)
        ack = QCheckBox("I have read this. I am responsible for what this file holds."); v.addWidget(ack)
        lbl = D.label("", "muted"); v.addWidget(lbl)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel); v.addWidget(bb)
        bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)

        def chosen():
            return [a for a, cb in boxes.items() if cb.isChecked()]

        def refresh():
            try:
                c = gather(page, chosen(), ev.isChecked(), tv.isChecked())["counts"]
            except Exception:
                diag.swallowed(); c = {}
            total = sum(c.get(a, 0) for a in chosen())
            for a, title in TP.AREAS:
                boxes[a].setText(f"{title}  ({c.get(a, 0)} waiting)" if boxes[a].isChecked() else f"{title}  (left out)")
            lbl.setText(("Nothing new to send." if not total else f"{total} item{_pl(total)} to send.") + ("" if ack.isChecked() else "  Tick the box above to save."))
            bb.button(QDialogButtonBox.Save).setEnabled(bool(ack.isChecked() and total))
        for w in list(boxes.values()) + [ev, tv, ack]:
            w.toggled.connect(lambda _on: refresh())
        refresh()
        if dlg.exec() != QDialog.Accepted:
            return None
        areas, everything, text, acknowledged = chosen(), ev.isChecked(), tv.isChecked(), ack.isChecked()
        if out is None:
            import datetime, getpass
            name = (f"Stationkeeper_Training_Data_{re.sub(r'[^A-Za-z0-9]+', '', getpass.getuser()) or 'user'}_"
                    f"{datetime.datetime.now():%Y.%m.%d-%H%M}{TP.EXT}")
            out, _ = QFileDialog.getSaveFileName(page, "Save to the APPROVED SHAREPOINT folder only", name, f"Training data (*{TP.EXT})")
            if not out:
                return None
    if not acknowledged:
        return None
    r = TP.build(out, app_gui.CONFIG_DIR, app_version=app_gui.APP_VERSION, acknowledged=True,
                 **_helper(page.host).tp_args(areas, everything, text))
    c = r["counts"]
    diag.activity("training_data_sent", n=sum(c.values()), items=1 if text else 0)
    page.host.toast("Nothing new to send." if not r["path"] else f"Saved {os.path.basename(out)}: "
                    + ", ".join(f"{n} {a}" for a, n in c.items() if n))
    page.refresh()
    return r
