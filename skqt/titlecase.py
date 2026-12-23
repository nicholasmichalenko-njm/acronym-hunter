"""4.290.0: titles and button text in title case (his words 2026-12-21: "I want first letter capitalized titles and
button text. Example, This Effort, This Document"; his card 2026-12-22 02:12Z "Chicago: small words lower").

One display rule, not a rewrite of the words: the code keeps its labels as written (and tests, the glossary and the
help still read them so), and the app's style draws them in title case. So a label renamed later shows capitalized
with nothing more to do. Drawn in title case: button text (push and tool buttons), tab names, group box titles,
menu entries, Settings' section list, and labels whose role is a title (page, card and section titles, empty-state
headings). Left as written: window title bars (they carry the effort's and files' names), check box and option text,
sentences, hovers, notes, messages, lists, tables and boxes the person types in, and anything marked keep() (a button
whose text is data: a meaning, a draft's name, a version).

Title case is Chicago's (8.159 to 8.162), the rule Copy Review's heading check uses (techheads): first and last words
and a word after a colon capitalized; articles, and, but, for, or, nor and short prepositions lower case; each part
of a hyphenated compound capitalized. For labels it only ever raises a first letter: a capital in the code is never
lowered, and a word with a capital inside, a numeral, a dot, an underscore, a slash or an @ (an acronym, a file name,
a version, an address) is left as written. Rules only; nothing leaves the PC."""
import re

KEEP = "sk_case"                 # widget property: "keep" leaves its text as written; "title" on a list of sections draws
                                 # its rows in title case (Settings' section list)
UNITS = frozenset({"pt", "in", "mm", "cm"})      # after a number, a unit is left as written
TITLE_ROLES = frozenset({"title", "display", "h3"})
_TOKEN = re.compile(r"[^\s]+|\s+")
_CACHE = {}


def keep(widget):
    """Leave this widget's text as written (its text is data)."""
    widget.setProperty(KEEP, "keep")
    return widget


def kept(widget):
    try:
        return widget is not None and widget.property(KEEP) == "keep"
    except (RuntimeError, AttributeError):
        return False


def _data_word(core):
    return (any(c.isdigit() for c in core) or any(c in core for c in "._/\\@#$%=<>{}[]|~`")
            or (len(core) > 1 and any(c.isupper() for c in core[1:])))


def tc(text):
    """The label in title case (Chicago), raising first letters only."""
    if not text or not isinstance(text, str):
        return text
    got = _CACHE.get(text)
    if got is not None:
        return got
    if "\t" in text:                                  # a menu entry and its shortcut: only the words before the tab
        a, b = text.split("\t", 1)
        out = tc(a) + "\t" + b
    elif "\n" in text:
        out = "\n".join(tc(x) for x in text.split("\n"))
    else:
        out = _line(text)
    if len(_CACHE) > 20000:
        _CACHE.clear()
    _CACHE[text] = out
    return out


def _line(text):
    from techheads import SMALL
    toks = _TOKEN.findall(text)
    words = [i for i, t in enumerate(toks) if not t.isspace() and re.search(r"[A-Za-z]", t)]
    out = list(toks)
    after_colon = True
    for n, i in enumerate(words):
        tok = toks[i]
        gap = "".join(toks[(words[n - 1] + 1) if n else 0:i])
        ends = bool(re.search(r"[:?!\u2014\u2013]\s*$|(^|\s)-\s*$", gap))
        if n:
            prev = toks[words[n - 1]]
            after_colon = prev[-1:] in (":", "?", "!") or ends or bool(re.search(r"[\u2014\u2013]|(^|\s)-(\s|$)", gap + " "))
        if any(c.isdigit() for c in gap) and not ends:
            after_colon = False                       # "1 of 1": a number between ends the colon's reach
        last = n == len(words) - 1
        m = re.match(r"^([^A-Za-z]*)(.*?)([^A-Za-z]*)$", tok)
        lead, core, trail = m.group(1), m.group(2), m.group(3)
        if any(q in lead for q in "\"'\u2018\u201c"):  # a quoted word is said as written
            continue
        bare = tok.lstrip("([{+").rstrip(".\u2026,:;!?)]}").replace("'", "").replace("\u2019", "").replace("-", "")
        if not core or _data_word(bare) or (core in UNITS and re.search(r"\d\s*$", gap)):    # 4.305.0: "Use 12 pt"
            continue
        parts = core.split("-")
        for k, part in enumerate(parts):
            if not part or not part[0].islower():
                continue
            first = after_colon and k == 0
            small = part.lower().rstrip("'\u2019") in SMALL
            if k > 0 and small:
                continue
            if small and not first and not (last and k == len(parts) - 1):
                continue
            parts[k] = part[0].upper() + part[1:]
        out[i] = lead + "-".join(parts) + trail
    return "".join(out)


def widget_wants(w):
    """Whether a widget's own text is drawn in title case."""
    from PySide6.QtWidgets import QGroupBox, QLabel, QMenu, QMenuBar, QPushButton, QTabBar, QToolButton
    if w is None or kept(w):
        return False
    if isinstance(w, (QPushButton, QToolButton, QTabBar, QGroupBox, QMenu, QMenuBar)):
        return not _in_kept(w)
    if isinstance(w, QLabel):
        return w.property("role") in TITLE_ROLES and not _in_kept(w)
    return False


def _in_kept(w):
    p = w.parentWidget()
    for _ in range(3):
        if p is None:
            return False
        if kept(p):
            return True
        p = p.parentWidget()
    return False


# ------------------------------------------------------------------ the style's hooks (skqt/motion._Style)
def item_text(painter, rect, flags, text):
    """(the text to draw, a narrower font or None) for the style's drawItemText. The widget being painted decides; a
    title that would not fit its room is drawn a little tighter (letters at most 8% closer), else as written, so
    nothing is ever cut off."""
    if not text:
        return text, None
    try:
        dev = painter.device()
    except RuntimeError:
        return text, None
    from PySide6.QtWidgets import QComboBox, QTabBar, QWidget
    if not isinstance(dev, QWidget):
        return text, None
    from . import fitwords
    if isinstance(dev, QComboBox):                    # 4.324.0: a drop-down's choice is data: as written, never cut
        return fitwords.fit(painter, rect, flags, text, text)
    if not widget_wants(dev):
        if fitwords.is_button(dev):                   # a button whose words are data: as written, never cut
            return fitwords.fit(painter, rect, flags, text, text)
        return text, None
    t = tc(text)
    if fitwords.is_button(dev):                       # 4.324.0: never cut on both sides, whatever its room
        return fitwords.fit(painter, rect, flags, text, t)
    from PySide6.QtCore import Qt
    if flags & Qt.TextWordWrap or "\n" in t:
        return t, None
    fm = painter.fontMetrics()
    room = rect.width()
    if isinstance(dev, QTabBar):                      # 4.324.0: the tabs Qt makes itself are sized without title case
        room += fitwords.TAB_SPILL
    need, had = fm.horizontalAdvance(t), fm.horizontalAdvance(text)
    if need <= room:
        return t, None
    from PySide6.QtWidgets import QLabel
    label = isinstance(dev, QLabel)
    if had > room and not label:                      # a tab or a box title: Qt has already shortened it
        return t, None
    from PySide6.QtGui import QFont, QFontMetrics
    for pct in (98, 96, 94, 92):
        f = QFont(painter.font())
        f.setLetterSpacing(QFont.PercentageSpacing, pct)
        if QFontMetrics(f).horizontalAdvance(t) <= room:
            return t, f
    if dev.property("role") == "display":             # 4.324.0: a page's title gets smaller before it loses a word
        got = fitwords.smaller(painter.font(), t, room)
        if got is not None:
            return t, got
    if had > room:                                    # 4.324.0: a title a narrow window squeezes ends in "..."
        return fm.elidedText(t, Qt.ElideRight, room), None
    return text, None


def row_option(option, widget):
    """A row of a list marked "title" (a list of sections, as Settings'), its words in title case."""
    try:
        if widget is None or widget.property(KEEP) != "title":
            p = widget.parentWidget() if widget is not None else None      # the view's viewport is handed in
            if p is None or p.property(KEEP) != "title":
                return option
    except (RuntimeError, AttributeError):
        return option
    from PySide6.QtWidgets import QStyleOptionViewItem
    t = tc(option.text)
    if t == option.text:
        return option
    o = QStyleOptionViewItem(option)
    o.text = t
    return o


def menu_option(option, widget):
    """A menu entry's option with its words in title case (its shortcut after the tab kept)."""
    if not widget_wants(widget) or not getattr(option, "text", ""):
        return option
    from PySide6.QtWidgets import QStyleOptionMenuItem
    t = tc(option.text)
    if t == option.text:
        return option
    o = QStyleOptionMenuItem(option)
    o.text = t
    return o


def wider(ct, option, size, widget):
    """A menu entry's size with room for its words in title case (buttons, tabs and titles: install_sizes)."""
    from PySide6.QtWidgets import QStyle
    if ct not in (QStyle.CT_MenuItem, QStyle.CT_MenuBarItem):
        return size
    text = getattr(option, "text", "") or ""
    if not text or not widget_wants(widget):
        return size
    grow = _grow(option.fontMetrics, text)
    if grow > 0:
        size.setWidth(size.width() + grow)
    return size


def _grow(fm, text):
    """How much wider text is in title case (the words before a tab), measured as Qt measures a button's text."""
    t = tc(text)
    if t == text:
        return 0
    from PySide6.QtCore import Qt
    a, b = t.split("\t")[0], text.split("\t")[0]
    return fm.size(Qt.TextShowMnemonic, a).width() - fm.size(Qt.TextShowMnemonic, b).width()


def _wider_hint(orig, text_of):
    def hint(self, *a):
        s = orig(self, *a)
        try:
            if widget_wants(self):
                g = _grow(self.fontMetrics(), text_of(self, *a) or "")
                if g > 0:
                    s.setWidth(s.width() + g)
        except RuntimeError:
            pass
        return s
    hint._sk_title = True
    return hint


def install_sizes():
    """Buttons, tabs and titles measure their words in title case, so nothing drawn is cut off. Qt sizes a button by
    its own text, which stays as the code wrote it; these widgets' size hints (asked by Qt's layouts) add the
    difference. Their least sizes are left as they were, so a narrow panel never grows a scroll bar: there the words are
    drawn a little tighter, or as written (item_text). Group box titles take the words in title case from their style option."""
    from PySide6.QtWidgets import QGroupBox, QLabel, QPushButton, QTabBar, QToolButton
    if getattr(QPushButton.sizeHint, "_sk_title", False):
        return
    from . import fitwords
    for cls in (QPushButton, QToolButton):            # 4.324.0: with the thicker edge and the heavier letters too
        cls.sizeHint = fitwords.button_hint(cls.sizeHint)
    QLabel.sizeHint = _wider_hint(QLabel.sizeHint, lambda w: "" if w.wordWrap() else w.text())
    QTabBar.tabSizeHint = fitwords.tab_hint(QTabBar.tabSizeHint)
    orig = QGroupBox.initStyleOption

    def group_option(self, option):
        orig(self, option)
        try:
            if widget_wants(self):
                option.text = tc(option.text)
        except RuntimeError:
            pass
    group_option._sk_title = True
    QGroupBox.initStyleOption = group_option
