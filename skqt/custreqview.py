"""What the Customer Requires, first on the effort's Formatting page (4.305.0; step SF-3 of
claude/stationkeeper-shred-one-menu-direction.md, "Shred feeds the matrix and the formatting"): one row per rule of the
customer's with a link to its sentence in Shred, what the effort uses, Met, Not met or Read, Not Confirmed, and the button
that settles it. What is not met comes first. The effort's value changes only on Use. The rows are custreq.py's.
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QTableWidget, QTableWidgetItem, QWidget

import custreq as CR
import diag
from . import design as D

COLOR = {CR.NOT_MET: "crit", CR.READ: "warn", CR.MET: "ok", CR.CONFIRMED: "ok"}


def _matrix(host):
    return host.review.M if getattr(host, "review", None) is not None else None


def add_card(page, v):
    page.cr_card = D.Card("What the Customer Requires")
    page.cr_count = page.cr_card.add(D.label("", "muted"))
    t = page.cr_table = QTableWidget(0, 6)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.setSelectionMode(QAbstractItemView.NoSelection)
    t.verticalHeader().setVisible(False); t.setWordWrap(True); t.setAccessibleName("What the customer requires")
    hh = t.horizontalHeader()
    for c, mode in enumerate((QHeaderView.ResizeToContents, QHeaderView.Stretch, QHeaderView.ResizeToContents, QHeaderView.Stretch,
                              QHeaderView.ResizeToContents, QHeaderView.ResizeToContents)):
        hh.setSectionResizeMode(c, mode)
    tuned(t)
    vh = t.verticalHeader(); vh.setMinimumSectionSize(40); vh.setSectionResizeMode(QHeaderView.ResizeToContents)
    t.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)                  # the page scrolls, not the table
    page.cr_timer = QTimer(page); page.cr_timer.setSingleShot(True); page.cr_timer.setInterval(0)
    page.cr_timer.timeout.connect(lambda: _fit(t))
    vh.sectionResized.connect(lambda *_a: page.cr_timer.start())
    page.cr_card.add(t)
    page.cr_rows, page.cr_buttons = [], {}
    v.addWidget(page.cr_card)
    return page.cr_card


def tuned(t):
    """The columns keep the widths set here: they fit their words (skqt/adaptive.py leaves a tuned table alone)."""
    t.setProperty("sk_tuned", True)
    t.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel); t.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)


def _fit(t):
    """As tall as its rows."""
    t.setFixedHeight(t.horizontalHeader().sizeHint().height() + t.verticalHeader().length() + 2 * t.frameWidth() + 2)


def count_line(rows):
    n = CR.counts(rows)
    if not n["all"]:
        return "No formatting rule yet. Mark one in Shred with Formatting Requirement, or add the customer's documents."
    return f"{n['all']} rule{'' if n['all'] == 1 else 's'} found. {n['not']} not met. {n['read']} read, not confirmed."


def show(page):
    h, t = page.host, page.cr_table
    try:
        page.cr_rows = rows = CR.for_ws(h.config_dir, h.ws, _matrix(h))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        page.cr_rows = rows = []
    page.cr_count.setText(count_line(rows))
    t.setVisible(bool(rows))
    t.setHorizontalHeaderLabels(["Setting", "Customer Requires", "From", f"{h.effort_name} Uses", "Status", ""])
    t.setRowCount(len(rows)); page.cr_buttons = {}
    tk = D.tokens()
    for i, x in enumerate(rows):
        where = "" if x["where"] in ("", "Whole proposal") or x["where"] in x["setting"] else f"\n{x['where']}"
        needs = x["requires"] + (f"\nexcept {x['except']}" if x["except"] else "")
        for c, text in ((0, x["setting"] + where), (1, needs), (3, x["uses"]), (4, x["status"])):
            it = QTableWidgetItem(text); it.setToolTip(x["sentence"] if c == 1 else text)
            if c == 4:
                it.setForeground(QColor(tk[COLOR[x["status"]]]))
            t.setItem(i, c, it)
        t.setItem(i, 2, QTableWidgetItem(x["from"] if not x["sid"] else ""))
        if x["sid"]:
            t.setCellWidget(i, 2, __import__("skqt.titlecase", fromlist=["x"]).keep(D.button((x["from"] or "Show in Shred").replace("&", "&&"), "ghost", lambda _c=False, s=x["sid"]: show_piece(page, s),
                                           "Opens the sentence in Shred: " + x["sentence"][:200])))
        w = QWidget(); hb = QHBoxLayout(w); hb.setContentsMargins(4, 2, 4, 2); hb.setSpacing(4)
        got = {}
        if x["want"]:
            got["use"] = D.button(f"Use {x['want']}", None, lambda _c=False, k=x["key"]: settle(page, k, True),
                                  f"{h.effort_name} takes the customer's value. The Global Standards stay as they are")
        if x["status"] == CR.READ:
            got["keep" if not x["met"] else "confirm"] = D.button("Confirm" if x["met"] else "Keep Ours", "ghost" if not x["met"] else None,
                lambda _c=False, k=x["key"]: settle(page, k, False),
                "The app read this rule right" if x["met"] else f"The rule is the customer's, and the effort keeps its own value. It stays here as {CR.NOT_MET}")
        for b in got.values():
            hb.addWidget(b)
        hb.addStretch(1); t.setCellWidget(i, 5, w); page.cr_buttons[x["key"]] = got
    page.cr_timer.start()
    return rows


def settle(page, key, use):
    """Use, Keep Ours or Confirm on a row. Returns what the effort took."""
    h = page.host
    x = next((r for r in page.cr_rows if r["key"] == key), None)
    if x is None:
        return None
    done = CR.settle(h.config_dir, h.ws, [x], use)
    diag.activity("customer_rule_used" if use else "customer_rule_confirmed")
    h.status(f"{h.effort_name} now uses {x['want']}." if done else f"{x['setting']}: confirmed.")
    page.refresh()
    try:
        h.changed()
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return done


def show_piece(page, sid):
    """The rule's sentence, on its page in Shred."""
    h = page.host
    if h.review is None or h.go("assign") is False:
        return False
    h.assign_page.select(sid)
    return True
