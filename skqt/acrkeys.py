"""The acronym tool's keys (4.281.0). His words, 2026-12-21: "I also noticed that in the hover text, it mentions some keys
to do things more quickly, but when I attempted those, they don't work. I think I need to remove the key text in the hovers
and just verify that assigning hotkeys to some actions is still available in the settings. I don't want them assigned by
default, and I just don't want the text in the hover to confuse people if they're not assigned."

Found: the card's letters (X, R, F, M, T, 1 to 5, 0, A B U S, N, K) were made on the page view only, so they did nothing
once a click in the term list beside the page (Decide) had the focus. Now none has a key until one is set on Settings >
Keyboard shortcuts (keys.py, "acr:" names); a set key is made on the whole Acronyms page, so it acts on the open card
wherever the focus is there, and on As a list's selected term when that tab shows. A key alone never acts while typing in
a box. Enter (the main button) and Esc stay as Windows has them. Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
import keys as K


def install(page):
    """One shortcut per acronym action on the Acronyms page (none has a key until the person sets one)."""
    page.acr_keys = [K.make(K.ACR + n, page, lambda n=n: press(page, n), context=Qt.WidgetWithChildrenShortcut)
                     for n in K.ACR_KEYS if not n.startswith("fu_")]
    return page.acr_keys


def blocked(name):
    """A key alone (no Ctrl or Alt) is not taken while a box to type in has the focus."""
    from .acrlayout import _typing
    k = K.key(K.ACR + name).casefold()
    return _typing() and "ctrl+" not in k and "alt+" not in k


def press(page, name):
    """The action of a set key: on the open card, or on As a list's selected term. True when something took it."""
    if blocked(name):
        return False
    stack = getattr(page, "tab_stack", None)
    if stack is not None and stack.currentWidget() is getattr(page, "list_w", None):
        from . import acrlayout as AL
        if name == "add":
            return AL.add_current(page) is not None
        if name == "not":
            return AL.not_term_current(page) is not None
        if name.startswith("meaning"):
            return AL.pick_suggestion(page, int(name[-1])) is not None
        return False
    from . import acrselbar as SB
    return SB.key(page.onpage, K.ACR_KEYS[name][0])


def tip(name, words):
    """A hover's words, with the key the person set for it (none named while it has none)."""
    return words + K.tip(K.ACR + name)
