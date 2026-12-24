"""A held place on Decide (4.348.0, HP-A; acrdoubt.py says which places and why). His words, 2026-12-24 02:42 MT: "the issue
is knowing if all the found items for that acronym are accurate"; his cards: "Settle the sure, hold the doubtful", "Hold once
per document", "Keep both meanings". The Decision Card says why the place is held and assigns the term to a meaning, by his
words 2026-12-24 14:47 MT: "It needs to be very clear that the decision is to assign it to the meaning. And if there is more
than one meaning, then maybe it could show the multiple potential meanings for the acronym only when there are more than one".
Several possible meanings: "What does PDR mean in this document?" and a button for each; one press assigns it. One: a single
button, Assign to that meaning (Enter). A meaning that is not on the list is added to it, beside those there. The app never
picks one of several. The Quick Bar has the single button, or Choose Meaning, which opens the card. Author Review keeps the
list as it is, marks the term and settles the place. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

import acrdoubt as DB
import diag
from . import cardtiles as CT, design as D

ON_LIST, ADDS = "On your list", "adds it to your list"
SAID = "Found in this document"
PICK, CHOOSE = "Pick a Meaning Above", "Choose Meaning"
SHOWN = 3               # past this many the choices scroll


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


def of(op, terms):
    """The hold of the find a card is opening on, or None."""
    return DB.held(op.session, getattr(op, "key", None), terms[0]) if len(terms) == 1 else None


def prepare(op, f, terms):
    """Before the card is laid out: its hold."""
    f.held, f.why_held, f.choices_held = of(op, terms), None, []
    return f.held


def where(f):
    return "at this place" if f.held["id"] else "in this document"


def possible(f):
    """[(meaning, where it is from)]: the list's, then the one the document says, then every other one known."""
    s, t = f.op.session, f.terms[0]
    out = [(m, ON_LIST) for m in DB.listed(DB._definition(s, t))]
    have = {DB.norm(m) for m, _src in out}
    more = [(f.held["other"], SAID)] if f.held["other"] and f.held["why"] != "several" else []
    for m, src in more + [(x["definition"], x["src"]) for x in f.all_means if not x["decided"]]:
        if DB.norm(m) and DB.norm(m) not in have:
            have.add(DB.norm(m)); out.append((m, f"{src}, {ADDS}"))
    return out


def line(f, col):
    """Why it is held, on the card's own notes."""
    f.why_held = D.label(f.held["line"], None)
    f.why_held.setStyleSheet(f"color:{D.tokens()['warn']}"); f.why_held.setToolTip(f.held["tip"])
    col.addWidget(f.why_held)


def meanings(op, f, m):
    """In place of the card's meanings: with several possible, the question and a button for each; then the box to type
    another. m: the card's own column."""
    from . import cardrows as CR, decidecard as DD
    t, f.offers = f.terms[0], possible(f)
    f.inline_rows, f.sug_btns, f.mean_scroll, f.b_all, f.asks = [], [], None, None, None
    box, col = DD._box()
    if len(f.offers) > 1:
        f.asks = D.label(f"What does {t} mean {where(f)}?", None); f.asks.setTextFormat(Qt.PlainText)
        f.asks.setStyleSheet("font-weight:600"); m.addWidget(f.asks)
        inner = QWidget(); ic = QVBoxLayout(inner); ic.setContentsMargins(6, 6, 6, 2); ic.setSpacing(4)
        for mean, src in f.offers:
            b = D.button(mean, "secondary", lambda _c=False, mean=mean: assign(op, f, mean), tip(f, mean, src))
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed); b.small = Small(b, mean, src)
            ic.addWidget(b); f.choices_held.append(b)
        ic.addStretch(1)
        sa = QScrollArea(); sa.setWidget(inner); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        many = len(f.offers) > SHOWN                          # the next one is cut in half, so the scroll is seen
        sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn if many else Qt.ScrollBarAlwaysOff)
        n = SHOWN - 0.5 if many else len(f.offers)
        sa.setFixedHeight(max(CR.MEANS_H, int(n * (f.choices_held[0].sizeHint().height() + 4)) + 6)); col.addWidget(sa)
        f.mean_scroll = f._scroll = sa
    DD._typed_row(f, col)
    f.typed.setPlaceholderText("Another meaning: type it"); f.typed.setToolTip("Right-click for subscript, superscript and symbols")
    m.addWidget(box)


def keys(f):
    """The meanings' keys press their buttons; there is nothing to pick first."""
    for k in range(1, 6):
        f.keys[str(k)] = (lambda k=k: f.choices_held[k - 1].click() if k <= len(f.choices_held) else None)
    f.keys["0"] = f.keys["M"] = lambda: None


def tip(f, mean, src=""):
    t = f.terms[0]
    return (f"{t} means {mean} {where(f)}. " + ("Your list stays as it is." if src == ON_LIST or not src else
            f"{mean} is added to {t} on the effort list, beside the meanings there."))


def meant(f):
    """The meaning the main button assigns: the one typed, or the only one possible; "" while there are several."""
    typed = " ".join(f.typed.text().split())
    return typed or (f.offers[0][0] if len(f.offers) == 1 else "")


def on_list(f, mean):
    return DB.norm(mean) in {DB.norm(m) for m in DB.listed(DB._definition(f.op.session, f.terms[0]))}


def words(f):
    """The main button follows the box (decidecard.relabel)."""
    if getattr(f.main, "small", None) is None:
        f.main.small = Small(f.main)
    mean = meant(f)
    src = ON_LIST if not mean or on_list(f, mean) else ADDS
    f.main.setEnabled(bool(mean))
    f.main.small.say(f"Assign to {mean}" if mean else PICK, (where(f)[:1].upper() + where(f)[1:] + (f", {ADDS}" if src == ADDS else "")) if mean else "")
    f.main.setToolTip(tip(f, mean, src) if mean else f"Assign {f.terms[0]}: pick its meaning above, or type another")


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
    return op.decided("", undo=undo, line=f"{t} means {mean} {where(f)}." + (" It is added to the effort list." if use == "both" else ""))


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
    """Assigns the only possible meaning; with several, opens the card, where they are."""
    return f.main.click() if meant(f) else __import__("skqt.cardmin", fromlist=["x"]).peek(op)


def bar_fill(q, f):
    """The bar's button and line at this find. True when it is a held place."""
    on = getattr(f, "held", None) is not None
    b = q.held["assign"]
    b.setVisible(on)
    if on:
        mean = meant(f)
        b.setText(b.fontMetrics().elidedText(f"Assign to {mean}", Qt.ElideRight, 260) if mean else CHOOSE)
        b.setToolTip(f.main.toolTip() if mean else f"Opens the Decision Card with the {len(f.offers)} meanings {f.terms[0]} may have")
        q.line = f"{f.terms[0]}: {f.held['line'][:1].lower()}{f.held['line'][1:]}"
    return on
