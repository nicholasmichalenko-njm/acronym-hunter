"""A held place on Decide (4.348.0, HP-A; acrdoubt.py says which places and why). His words, 2026-12-24 02:42 MT: "the issue
is knowing if all the found items for that acronym are accurate"; his cards: "Settle the sure, hold the doubtful", "Hold once
per document", "Keep both meanings". The Decision Card says why the place is held and assigns the term to a meaning, by his
words 2026-12-24 14:47 MT: "It needs to be very clear that the decision is to assign it to the meaning. And if there is more
than one meaning, then maybe it could show the multiple potential meanings for the acronym only when there are more than one".
Several possible meanings: "What does PDR mean in this document?", he picks one, and the one button says what will happen (his words
14:53 MT: "if a single meaning is added and the user selects another from the list or types one in that is different from
what was already been added, the button should say add as another meaning"): Assign to a meaning on the list, Add as Another
Meaning for a new one. One pick at a time, since the question has one answer. The app never picks one of several; with only
one possible, it is the button's. The Quick Bar has the same button, or Choose Meaning, which opens the card. Author Review keeps the
list as it is, marks the term and settles the place. Rules only (No AI); nothing leaves the PC."""
import re

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QRadioButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

import acrdoubt as DB
import diag
from . import design as D

ON_LIST, NEW, TEXT = "In Effort List", "New", "Found in Text"       # the tags, by his words 2026-12-24 14:54 MT
SAID = "Found in this document"
PICK, CHOOSE, ANOTHER = "Pick a Meaning Above", "Choose Meaning", "Add as Another Meaning"
SHOWN = 3               # past this many the choices scroll
WIDE, TALL = 356, 170   # a row's width on the card; the tallest the choices get before they scroll


class Small(QLabel):
    """A second, smaller line on a button, under its name. Both are cut to the button's width; the hover has them whole."""

    def __init__(self, b, name="", says=""):
        super().__init__(b)
        self.b = b
        self.setTextFormat(Qt.PlainText); self.setAttribute(Qt.WA_TransparentForMouseEvents)
        f = self.font(); f.setPointSizeF(8); f.setBold(False); self.setFont(f)
        b.installEventFilter(self)
        self.say(name, says)

    def eventFilter(self, _b, e):
        if e.type() in (QEvent.Resize, QEvent.EnabledChange):
            self.lay()
        return False

    def say(self, name, says):
        self.name, self.says = name, says
        self.b.setAccessibleName(f"{name}. {says}" if says else name)
        self.lay()

    def lay(self):
        fm, room, t = self.fontMetrics(), max(20, self.b.width() - 20), D.tokens()
        main = self.b.property("kind") == "primary"
        high = fm.lineSpacing() if self.says else 0
        self.b.setStyleSheet(f"QPushButton{{padding:0px 9px {high}px 9px;font-weight:600;text-align:{'center' if main else 'left'}}}")
        self.b.ensurePolished()
        self.b.setText(self.b.fontMetrics().elidedText(self.name, Qt.ElideRight, room))
        self.setAlignment(Qt.AlignHCenter if main else Qt.AlignLeft)
        self.setText(fm.elidedText(self.says, Qt.ElideRight, room)); self.setVisible(bool(self.says))
        self.setStyleSheet("background:transparent;font-size:8pt;font-weight:400;color:"
                           + (t["faint"] if not self.b.isEnabled() else t["go_fg"] if main else t["muted"]))
        self.setGeometry(10, (self.b.height() + self.b.fontMetrics().height() - high) // 2, room, high)


class Choice(QFrame):
    """One meaning to pick: a round mark, the meaning, and a bold tag that says where it is from: In Effort List in green, as the row is,
    Found in 2. PLAN in amber, the others quiet. The one
    picked has a thick outline, so the green only ever says that it is on the list."""

    def __init__(self, f, mean, src):
        super().__init__()
        self.f, self.meaning, self.mine = f, mean, src == ON_LIST
        t = D.tokens()
        self.setObjectName("heldRow"); self.setCursor(Qt.PointingHandCursor); self.setToolTip(tip(f, mean, src))
        h = QHBoxLayout(self); h.setContentsMargins(7, 5, 7, 5); h.setSpacing(6)
        self.mark = QRadioButton(); self.mark.setAutoExclusive(False); self.mark.setFocusPolicy(Qt.NoFocus)
        self.tag = QLabel(tag(src, f.held.get("at", "")))
        self.mark.setAccessibleName(f"{mean}, {self.tag.text()}")
        self.mark.clicked.connect(lambda _c=False: self.take())
        self.text = QLabel(mean); self.text.setTextFormat(Qt.PlainText); self.text.setWordWrap(True)
        self.text.setStyleSheet("font-weight:600;background:transparent")
        self.text.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        fg, bg = (t["surface"], t["ok"]) if self.mine else (t["warn"], t["warn_soft"]) if src == SAID else (t["head"], t["head_soft"])
        self.tag.setStyleSheet(f"background:{bg};color:{fg};border-radius:4px;padding:2px 7px;font-size:8pt;font-weight:700")
        h.addWidget(self.mark); h.addWidget(self.text, 1)
        self.x, self.edit = {"definition": mean, "decided": self.mine}, None
        if self.mine:                                      # a misspelling on the list is corrected here, as on every card
            from . import decidecard as DD
            self.edit = QPushButton("Edit"); self.edit.setCursor(Qt.PointingHandCursor); self.edit.setFlat(True)
            self.edit.setStyleSheet(f"QPushButton{{border:0;background:transparent;color:{t['accent']};font-size:8pt;padding:0 4px;min-height:0;max-height:15px}}")
            self.edit.setToolTip("Correct this meaning in this effort's list (a misspelling)"); self.edit.ensurePolished()
            self.edit.clicked.connect(lambda: DD.edit(f.op, f, self)); h.addWidget(self.edit)
        h.addWidget(self.tag)
        f.mean_rows.append(self); self.show_on()

    def show_on(self, _on=None):
        """decidecard.refresh, after a pick or a letter typed: the one the button would use."""
        t, on = D.tokens(), bool(meant(self.f)) and DB.norm(meant(self.f)) == DB.norm(self.meaning)
        self.mark.setChecked(on)
        edge = f"2px solid {t['accent']};margin:0" if on else f"1px solid {t['ok'] if self.mine else t['border_strong']};margin:1px"
        self.setStyleSheet(f"QFrame#heldRow{{background:{t['ok_soft'] if self.mine else t['surface']};border-radius:6px;border:{edge}}}")

    def take(self):
        from . import decidecard as DD
        DD.choose(self.f, self.meaning)

    def mousePressEvent(self, _e):
        self.take()


def of(op, terms):
    """The hold of the find a card is opening on, or None."""
    return DB.held(op.session, getattr(op, "key", None), terms[0]) if len(terms) == 1 else None


def prepare(op, f, terms):
    """Before the card is laid out: its hold."""
    f.held, f.why_held, f.choices_held = of(op, terms), None, []
    return f.held


def found(at):
    """The tag of a meaning read in the document: its place, short (his words 2026-12-24 14:59 MT: "In this document is confusing.
    What is this referring to?"). at: acrtextdef.place's words ("under 2. PLAN", "p. 3", "slide 4")."""
    if at.startswith("under "):
        name = at[6:]
        number = re.match(r"\d+(\.\d+)*", name)
        return f"Found in {name}" if len(name) <= 14 else f"Found in {number[0]}" if number else TEXT
    return f"Found on {at}" if re.match(r"(p\.|slide|sheet) \d", at) else TEXT


def tag(src, at=""):
    """The short word on a meaning: where it is from."""
    if src in (ON_LIST, SAID):
        return ON_LIST if src == ON_LIST else found(at)
    low = src.casefold()
    return next((w for k, w in (("acronym database", "In Database"), ("customer", "From Customer"), ("text", TEXT)) if k in low), NEW)


def where(f):
    return "at this place" if f.held["id"] else "in this document"


def named(f):
    """The document answered for, by name: the line stays while the page moves on (4.350.0, D48)."""
    from .acrdocpick import shown
    return f"in {shown(DB._doc(f.op.key))}"


def possible(f):
    """[(meaning, where it is from)]: the list's, then the one the document says, then every other one known."""
    s, t = f.op.session, f.terms[0]
    out = [(m, ON_LIST) for m in DB.listed(DB._definition(s, t))]
    have = {DB.norm(m) for m, _src in out}
    more = [(f.held["other"], SAID)] if f.held["other"] and f.held["why"] != "several" else []
    for m, src in more + [(x["definition"], x["src"]) for x in f.all_means if not x["decided"]]:
        if DB.norm(m) and DB.norm(m) not in have:
            have.add(DB.norm(m)); out.append((m, src))
    return out


def line(f, col):
    """Why it is held, on the card's own notes; shown when the meanings to pick from do not say it (a doubtful reading)."""
    f.why_held = D.label(f.held["line"], None)
    f.why_held.setStyleSheet(f"color:{D.tokens()['warn']}"); f.why_held.setToolTip(f.held["tip"])
    col.addWidget(f.why_held)


def meanings(op, f, m):
    """In place of the card's meanings: with several possible, the question and each to pick; then the box to type another. m: the card's own column."""
    from . import cardrows as CR, decidecard as DD
    t, f.offers = f.terms[0], possible(f)
    f.inline_rows, f.sug_btns, f.mean_scroll, f.b_all, f.asks = [], [], None, None, None
    box, col = DD._box()
    if len(f.offers) > 1:
        f.asks = D.label(f"What does {t} mean {where(f)}?", None); f.asks.setTextFormat(Qt.PlainText)
        f.asks.setStyleSheet("font-weight:600"); m.addWidget(f.asks)
        f.why_held.setVisible(f.held["why"] == "read")        # his words 14:55 MT: "the line above about it being in the doc can go away"; the tag says it
        inner = QWidget(); ic = QVBoxLayout(inner); ic.setContentsMargins(6, 6, 6, 2); ic.setSpacing(4)
        for mean, src in f.offers:
            b = Choice(f, mean, src); ic.addWidget(b); f.choices_held.append(b)
        ic.addStretch(1)
        sa = QScrollArea(); sa.setWidget(inner); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        many = len(f.offers) > SHOWN                          # the next one is cut in half, so the scroll is seen
        sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn if many else Qt.ScrollBarAsNeeded)
        inner.ensurePolished(); [x.ensurePolished() for b in f.choices_held for x in b.findChildren(QWidget)]      # its own type, or the rows measure tall
        high = [b.heightForWidth(WIDE) + 4 for b in f.choices_held[:SHOWN]]
        sa.setFixedHeight(max(CR.MEANS_H, min(TALL, sum(high) - (high[-1] // 2 if many else 0) + 8))); col.addWidget(sa)
        f.mean_scroll = f._scroll = sa
    DD._typed_row(f, col)
    f.typed.setPlaceholderText("Another meaning: type it"); f.typed.setToolTip("Right-click for subscript, superscript and symbols")
    m.addWidget(box)


def keys(f):
    """A meaning's key picks it; Enter presses the button."""
    for k in range(1, 6):
        f.keys[str(k)] = (lambda k=k: f.choices_held[k - 1].take() if k <= len(f.choices_held) else None)
    f.keys["0"] = f.keys["M"] = lambda: None


def tip(f, mean, src=ON_LIST):
    t = f.terms[0]
    if src == ON_LIST:
        return f"{t} means {mean} {where(f)}. Your list stays as it is."
    if src == SAID:
        src = (f"{f.held['line']}. " + (f"These words start with the letters of {t}, so they may be what it means" if f.held["why"] == "phrase"
                                        else f"{f.held['tip'].split(':')[0]}") + ". Not on your list yet")
    return (f"{src}. " if src != NEW else "") + f"{t} means {mean} {where(f)}, and {mean} is added to {t} on the effort list, beside the meanings there."


def meant(f):
    """The meaning the main button is for: the one typed, the one picked, or the only one possible; "" while he has yet to pick."""
    typed = " ".join(f.typed.text().split()) if getattr(f, "typed", None) is not None else ""
    return typed or (f.picked[0] if f.chose and f.picked else "") or (f.offers[0][0] if len(f.offers) == 1 else "")


def on_list(f, mean):
    return DB.norm(mean) in {DB.norm(m) for m in DB.listed(DB._definition(f.op.session, f.terms[0]))}


def words(f):
    """The main button follows the box (decidecard.relabel)."""
    if getattr(f.main, "small", None) is None:
        f.main.small = Small(f.main)
    mean, t = meant(f), f.terms[0]
    mine = not mean or on_list(f, mean)
    f.main.setEnabled(bool(mean))
    if mean and not mine and DB.listed(DB._definition(f.op.session, t)):
        f.main.small.say(ANOTHER, f"Adds {mean} to {t}, used {where(f)}")
    else:                                                  # on the list, or the first meaning the term gets
        f.main.small.say(f"Assign to {mean}" if mean else PICK, (where(f)[:1].upper() + where(f)[1:] + ("" if mine else ", added to your list")) if mean else "")
    f.main.setToolTip(tip(f, mean, ON_LIST if mine else NEW) if mean else f"Pick what {t} means above, or type another meaning")


def assign(op, f, mean=None):
    """The term means this here: one line with Undo, then the next find."""
    t, mean = f.terms[0], mean or meant(f)
    if not mean:
        return None
    use = "same" if on_list(f, mean) else "both"
    undo = DB.answer(op.session, op.key, t, use, mean)
    if undo is None:
        return None
    if use == "same":
        diag.activity("acronym_held_same")
    else:
        diag.activity("acronym_held_both")
    return op.decided("", undo=undo, line=f"{t} means {mean} {named(f)}." + (" It is added to the effort list." if use == "both" else ""))


def review(op, f):
    """Author Review: the list's meaning stays, the term is marked for its author, the place is settled."""
    import acrreview as AR
    s, t = op.session, f.terms[0]
    ws = __import__("skqt.programdocpick", fromlist=["x"]).ws_of(op.page.host)
    undo = DB.answer(s, op.key, t, "same")
    if undo is None:
        return None
    AR.mark(ws, t, DB._definition(s, t), (s.results.get(t) or {}).get("locations") or [])
    diag.activity("acronym_held_review")
    return op.decided("", undo=lambda: (AR.clear(ws, t), undo()), line=f"{t} stays on the effort list as it is, marked Author review.")


# ------------------------------------------------------------------ the Quick Bar
def bar_buttons(q, make):
    """The one button on the Quick Bar, first; shown only at a held place. make: quickbar's own button."""
    q.held = {"assign": make("assign", CHOOSE, "add")}
    q.held["assign"].setIcon(QIcon())                      # not an Add: no plus


def bar_press(op, f, _key=None):
    """Presses the card's own button; with several and none picked, opens the card, where they are."""
    return f.main.click() if meant(f) else __import__("skqt.cardmin", fromlist=["x"]).peek(op)


def bar_fill(q, f):
    """The bar's button and line at this find. True when it is a held place."""
    on = getattr(f, "held", None) is not None
    b = q.held["assign"]
    b.setVisible(on)
    if on:
        mean = meant(f)
        b.setText(b.fontMetrics().elidedText(f.main.small.name, Qt.ElideRight, 260) if mean else CHOOSE)
        b.setToolTip(f.main.toolTip() if mean else f"Opens the Decision Card with the {len(f.offers)} meanings {f.terms[0]} may have")
        q.line = f"{f.terms[0]}: {f.held['line'][:1].lower()}{f.held['line'][1:]}"
    return on
