"""Every field has a name a screen reader can say (4.357.0; his pick I9, 2026-12-27: "Name every field for a screen
reader"). Without one a chooser is read as the value it holds ("Every kind") and a search box as nothing. name_all(page,
step) runs each time a page is shown and names only the fields that have no name yet, from what the page already says about them, in
this order: NAMES below, the label the field's form row or its layout puts before it, its hint, "Every kind" (the first
choice of a chooser), its tooltip. The name is never shown. Plain Qt; no AI."""
import re

from PySide6.QtWidgets import QAbstractSpinBox, QComboBox, QFormLayout, QLabel, QLineEdit, QPlainTextEdit

import diag

KINDS = (QLineEdit, QComboBox, QAbstractSpinBox, QPlainTextEdit)
EVERY = re.compile(r"^(?:Every|All|Any) (.+)$")
# a page -> {the field's name in the code: what it is}, where the page itself does not say it beside the field
NAMES = {
    "techedit": {"f_level": "Fix or check"},
    "rules": {"new_text": "Your own rule, in one sentence", "new_group": "Group of the new rule"},
    "checks": {"older": "Earlier version", "newer": "Later version"},
    "activity": {"f_who": "Whose activity", "f_when": "How far back"},
    "home": {"path.type": "Effort type"},
    "dashboard": {"path.type": "Effort type"},
    "record": {"due_date": "Proposal due, date", "due_time": "Proposal due, time", "internal": "Your internal number"},
    "acrlist": {"f_status": "Terms shown"},
    "keywords": {"s_side": "Whose phrases", "s_side_text": "The phrase, and where it is"},
    "settings": {"look": "Light or dark"},
    "setups": {"heads": "The sections, one a line"},
    "structure": {"heads": "The sections, one a line"},
    "sort": {"view": "View", "start": "Start the structure from"},
    "storyboards": {"graphics": "Graphic ideas, one a line"},
}


def _clean(text):
    text = re.sub(r"<[^>]+>|&nbsp;", " ", text or "").replace("&", "")
    return " ".join(text.split()).rstrip(" .:")


def _short(text, most=60):
    """The first sentence or part of it, when it is short enough to be a name."""
    t = _clean(re.split(r"(?<=[a-z)])[.:;(]\s*|\n", text or "", maxsplit=1)[0])
    return t if t and len(t) <= most else ""


def _find(lay, w):
    """(the layout that holds w, its place there), looking inside the layouts it holds."""
    i = lay.indexOf(w)
    if i >= 0:
        return lay, i
    for k in range(lay.count()):
        sub = lay.itemAt(k).layout()
        got = _find(sub, w) if sub is not None else None
        if got:
            return got
    return None


def _label(w):
    """The words the page puts before the field: its form row's, or the label just before it in its row or column."""
    par = w.parentWidget()
    lay = par.layout() if par is not None else None
    got = _find(lay, w) if lay is not None else None
    if not got:
        return ""
    lay, i = got
    if isinstance(lay, QFormLayout):
        lab = lay.labelForField(w)
        return _short(lab.text()) if isinstance(lab, QLabel) else ""
    prev = lay.itemAt(i - 1).widget() if i > 0 else None
    return _short(prev.text(), 40) if isinstance(prev, QLabel) else ""


def name_of(w, own=""):
    """What to call the field, or "" when nothing on the page says."""
    if own:
        return own
    lab = _label(w)
    if lab:
        return lab
    hint = _short(w.placeholderText(), 90) if hasattr(w, "placeholderText") else ""
    if hint:
        return hint
    if isinstance(w, QComboBox) and w.count():
        m = EVERY.match(_clean(w.itemText(0)))
        if m:
            return m.group(1)[:1].upper() + m.group(1)[1:]
    return _short(w.toolTip())


def name_all(page, step=""):
    """Names the page's fields that have none. Returns those still without one."""
    left = []
    own = {}
    for attr, words in NAMES.get(step, {}).items():
        w = page
        for part in attr.split("."):
            w = getattr(w, part, None)
        if w is not None:
            own[id(w)] = words
    for kind in KINDS:
        for w in page.findChildren(kind):
            try:
                if w.accessibleName() or isinstance(w.parentWidget(), (QComboBox, QAbstractSpinBox)):
                    continue
                words = name_of(w, own.get(id(w), ""))
                w.setAccessibleName(words) if words else left.append(w)
            except Exception:  # noqa: BLE001  a name is never worth a page that will not open
                diag.swallowed()
    return left
