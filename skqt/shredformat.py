"""A formatting rule in Shred's menu (4.305.0; step SF-3 of claude/stationkeeper-shred-one-menu-direction.md, "Shred feeds
the matrix and the formatting"), in place of the window that asked for it. The rule is read from the sentence into its
parts (what, value, applies to, where, exceptions), beside what the effort uses now. A rule the effort meets has one
button, Confirm. One it does not meet has two: Use 12 pt for Kestrel, or Keep 11 pt, and Flag It. The effort's value
changes only on Use (K2, agreed 2026-11-19); Enter never chooses between them. A sentence the app cannot read asks for
the parts here, under the option. The rules are custreq.py and formatread.py. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtWidgets import QComboBox, QLabel, QLineEdit

import custreq as CR
import diag
import formatread as FT
import subreq as SR
from . import design as D

WHOLE = "Whole proposal"


def _M(page):
    return page.R.M if getattr(page, "R", None) is not None else None


def _btn(*a, **k):
    return __import__("skqt.shredmenu", fromlist=["x"])._btn(*a, **k)


def _short(t, n=22):
    return t if len(t) <= n else t[:n - 3].rstrip() + "..."


def _name(page):
    return _short(page.host.effort_name or "This Effort", 16)


def _esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _filed(page, it):
    """The rules a person filed from this piece, as rows of custreq."""
    h = page.host
    return [x for x in CR.for_ws(h.config_dir, h.ws, _M(page)) if x["manual"] and x["sid"] == it.get("id")]


def read(page, it):
    """What the sentence sets, as rows of custreq (nothing is filed yet)."""
    h = page.host
    text = " ".join((it.get("text") or "").split())
    return [CR.row_of(h.config_dir, h.ws, {"key": SR.key_of(k, s), "kind": k, "subject": s, "value": v, "sentence": text,
                                          "doc": it.get("file", ""), "loc": "", "holds": True}, _M(page)) for k, s, v in FT.find(text)]


def _lines(col, pairs):
    muted = D.tokens()["muted"]
    lb = QLabel("<br>".join(f"<span style='color:{muted}'>{k}:</span> {_esc(v)}" for k, v in pairs if v))
    lb.setWordWrap(True); col.addWidget(lb)
    return lb


def fill(page, f, col, it, marked):
    """The lines for the one piece selected: suggested as a formatting rule, or already marked one."""
    f.fmt_rows, f.fmt_lines, f.use, f.keep, f.unmark = [], [], None, None, None
    rows = _filed(page, it) if marked else read(page, it)
    f.fmt_rows = rows
    for x in rows:
        f.fmt_lines.append(_lines(col, (("What", x["setting"]), ("Value", x["requires"]), ("Applies to", x["applies"]), ("Where", x["where"]),
                                        ("Except", x["except"]), (f"{_name(page)} uses now", x["uses"]),
                                        ("Status", x["status"] if marked and x["uses"] else ""))))
    want = ", ".join(x["want"] for x in rows if x["want"])
    ours = ", ".join(x["ours"] for x in rows if not x["met"])
    f.goes_to = QLabel("Goes to: Formatting"); col.addWidget(f.goes_to)
    if want:
        f.use = _btn(f"Use {_short(want)} for {_name(page)}", f"{page.host.effort_name} takes the customer's value: {want}. The Global Standards stay as they are",
                     lambda: take(page, it["id"], True), lead=True)
        col.addWidget(f.use)
    if ours and not marked:
        f.keep = _btn(f"Keep {_short(ours)}, and Flag It", f"Nothing changes. Formatting lists the rule as {CR.NOT_MET} until it is",
                      lambda: take(page, it["id"], False))
        col.addWidget(f.keep)
    if rows and not marked and not ours:
        f.take = _btn("Confirm", "The rule is the customer's, and the next piece opens", lambda: take(page, it["id"], False), lead=True)
        col.addWidget(f.take)
    if marked:
        f.show = _btn("Show in Formatting", "What the customer requires, beside what the effort uses",
                      lambda: __import__("skqt.shredgoesto", fromlist=["x"]).show_formatting(page))
        f.unmark = _btn("Take the Mark Off", "The rule filed from this piece goes. A value the effort took stays until you change it on Formatting",
                        lambda: unmark(page, it["id"]))
        col.addWidget(f.show); col.addWidget(f.unmark)


def waits(page, it):
    """The piece's rule is not met, so a person chooses Use or Keep."""
    return any(not x["met"] for x in read(page, it))


def _accepted(page, it):
    rec = (getattr(page, "sg", None) or {}).get(it.get("id"))
    if rec is not None and rec.get("cat") == "fmt":
        rec["state"] = "accepted"
        __import__("suggestrules").save_store(page.host.ws, page.sg)


def file(page, it, rules):
    """The rules of one piece, filed as the customer's with the piece as their source. Returns their keys."""
    from . import captureview as CV, makechecked as MC
    got = CV.file_rules(page.host, rules, None, MC.source_of(page, it))
    if got:
        _accepted(page, it)
        __import__("skqt.comppass", fromlist=["x"]).filed_format(page, [it])
    return got


def take(page, iid, use, go_on=True):
    """Confirm, Use or Keep: the rule is filed; with use the effort takes the customer's value. Returns the keys filed."""
    CP = __import__("skqt.comppass", fromlist=["x"])
    h, it = page.host, page.R.item(iid)
    if it is None:
        return []
    first = not _filed(page, it)
    rows = read(page, it) if first else _filed(page, it)
    got = file(page, it, FT.find(it.get("text", ""))) if first else [x["key"] for x in rows]
    if not got:
        return []
    done = CR.settle(h.config_dir, h.ws, rows, use)
    diag.activity("shred_format_used" if use else "shred_format_kept")
    want = ", ".join(x["want"] for x in rows if x["want"])
    msg = f"{h.effort_name} now uses {want}." if done else \
        f"{h.effort_name} keeps its own. The rule is {CR.NOT_MET} on Formatting." if any(not x["met"] for x in rows) else "Confirmed. It is on Formatting."
    h.changed()
    CP.done(page, msg)
    if first and go_on:
        CP.go_next(page)
    return got


def unmark(page, iid):
    """Take the Mark Off. Returns how many rules went."""
    import compmark as CM
    import goesto as GT
    M = _M(page)
    n = CR.unmark(page.host.ws, iid)
    if CM.marks(M).get(iid) == GT.FORMATTING:
        CM.marks(M).pop(iid)
        M.pending = True
    if __import__("pagemarks").take_off(page.host.ws, page.marks, iid, "format"):
        page.restyle()
    page.host.changed()
    diag.activity("shred_format_unmarked")
    __import__("skqt.comppass", fromlist=["x"]).done(page, "The mark is off.")
    return n


# ------------------------------------------------------------------ the option picked in the menu
def pick(page, rows):
    """Formatting Requirement picked: marked already, the mark comes off; read from the sentence, it is filed and the
    effort's value stays; a sentence the app cannot read asks for the parts under the option."""
    if not rows:
        return None
    GO = __import__("skqt.shredgoesto", fromlist=["x"])
    if all(GO.is_format(page, x) for x in rows):
        return sum(unmark(page, x["id"]) for x in rows) or 1
    n, ask = 0, None
    for it in rows:
        rules = FT.find(it.get("text", ""))
        if rules and not GO.is_format(page, it):
            n += len(take(page, it["id"], False, go_on=False))
        elif not rows[1:]:
            ask = it
    if ask is not None:
        page._fmt_ask = {"ids": [ask["id"]], "what": guess(ask.get("text", "")), "value": "", "where": WHOLE}
        return "ask"
    if not n:
        page.host.status("No value could be read from these. Select one piece to type its rule.")
        return None
    return n


def guess(text):
    """The setting a sentence is most likely about, for the list's first choice."""
    low = (text or "").casefold()
    for w, s in (("page limit", "Page limit"), ("pages", "Page limit"), ("margin", "Margins"), ("spac", "Line spacing"), ("table", FT.TABLES),
                 ("header", FT.HEADERS), ("footer", FT.HEADERS), ("foldout", FT.FOLDOUTS), ("paper", "Page size")):
        if w in low:
            return s
    return "Font"


def ask_box(page, f, col):
    """What, value and where, typed for a sentence the app cannot read."""
    a = page._fmt_ask
    M = _M(page)
    f.fmt_what = QComboBox(); f.fmt_what.setAccessibleName("What it sets")
    for s in CR.SUBJECTS:
        f.fmt_what.addItem(CR.SETTING.get(s, s), s)
    f.fmt_what.setCurrentIndex(max(0, f.fmt_what.findData(a["what"])))
    f.fmt_what.currentIndexChanged.connect(lambda _i: a.__setitem__("what", f.fmt_what.currentData()))
    f.fmt_value = QLineEdit(a["value"]); f.fmt_value.setPlaceholderText("Value, such as 12-point or 1 inch")
    f.fmt_value.textChanged.connect(lambda t: a.__setitem__("value", t))
    f.fmt_value.returnPressed.connect(lambda: ask_take(page))
    f.fmt_where = QComboBox(); f.fmt_where.setAccessibleName("Where it applies"); f.fmt_where.setMinimumContentsLength(16)
    f.fmt_where.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    import outline_ops as O
    f.fmt_where.addItems([WHOLE] + (O.labels(M) if M is not None else []))
    f.fmt_where.setCurrentIndex(max(0, f.fmt_where.findText(a["where"])))
    f.fmt_where.currentTextChanged.connect(lambda t: a.__setitem__("where", t))
    for x in (f.fmt_what, f.fmt_value, f.fmt_where):
        col.addWidget(x)
    col.addWidget(_btn("Mark It", "The rule goes to Formatting", lambda: ask_take(page), lead=True))
    col.addWidget(_btn("Cancel", "", lambda: __import__("skqt.shredmenu", fromlist=["x"]).escape(page)))
    f.fmt_value.setFocus()


def ask_take(page):
    a = getattr(page, "_fmt_ask", None)
    if not a:
        return None
    if not a["value"].strip():
        page.host.status("Type the value first.")
        return None
    it = page.R.item(a["ids"][0])
    if it is None:
        page._fmt_ask = None
        return None
    got = file(page, it, [CR.typed(a["what"], a["value"], a["where"])])
    page._fmt_ask = None
    page.host.changed()
    __import__("skqt.comppass", fromlist=["x"]).done(page, "Marked. It is on Formatting.")
    page.view.setFocus()
    return got
