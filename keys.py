"""Keyboard shortcuts, one list (4.133.0; steps H1 and H2 of claude/stationkeeper-hotkeys-direction.md; open item B26;
Nicholas 2026-12-04: "a page within settings to set hotkeys but I don't want all these letter things to be holding up
builds or influencing the design").

Every settable key is made through this list by its name (make), with the key the app has always given it. A person
changes a key on Settings > Keyboard shortcuts; it is kept on this PC only (keys.json in the config folder, as the time
zone and the look are) and a key already made takes the new one at once. Nothing gets a letter by default. Keys that
stay as Windows has them (Enter, Esc, Ctrl+Z, Ctrl+A...) are listed apart and cannot be set (K1). A key with no Ctrl
or Alt is allowed only on Shred's page, where nothing types (K3), and on Acronyms (4.281.0), where it never acts while
typing in a box. Rules only (No AI); nothing leaves the PC."""
import json, os, re

FILE = "keys.json"
EVERYWHERE = "Everywhere"
# name: (where, what it does, the starting key)
KEYS = {
    "search": (EVERYWHERE, "Find a piece by its words or number", "Ctrl+F"),
    "finder": (EVERYWHERE, "Find a page, an effort, a piece or a person, or start a door, a new effort or a new program", "Ctrl+K"),
    "guide": (EVERYWHERE, "The Guide, open at the page you are on", "F1"),
    "quick_note": (EVERYWHERE, "Add a Note", "Ctrl+Shift+N"),
    "note_this": (EVERYWHERE, "Note this: one line about the app, kept on this PC", "Ctrl+Shift+F"),
    "walk_notes": (EVERYWHERE, "Walk notes: the notes kept with Note this", "Ctrl+Shift+I"),
    "shred_fit": ("Shred", "Fit the page to the window", "Ctrl+0"),
    "shred_note": ("Shred", "Make a note from the pieces selected", ""),      # 4.363.0: was Send to idea tray; no key by default
    "shred_sort": ("Shred", "Sort the pieces into topics, or stop sorting", "Ctrl+T"),
}
# 4.256.0 (H3): every option of Shred's one menu, by "shred:" and its key, with no key until the person gives it one (a
# key alone, such as P, is allowed there: K3). It works on Shred and shows in the option's hover and its "?" card.
SHRED_OPTION = "shred:"


def _shred_options():
    try:
        import shredoptions
        return {SHRED_OPTION + k: ("Shred", w, "") for _g, _n, opts in shredoptions.groups() for k, w, _t in opts}
    except Exception:                                # noqa: BLE001  the list still holds the other keys
        return {}


KEYS.update(_shred_options())
# 4.281.0 (his words 2026-12-21: "I think I need to remove the key text in the hovers and just verify that assigning hotkeys
# to some actions is still available in the settings. I don't want them assigned by default"): the acronym tool's actions,
# by "acr:" and a name, with no key until the person gives one (a key alone, such as X, is allowed: it never acts while
# typing in a box). Each acts on the card that is open, wherever the focus is on the Acronyms page, the list beside it too.
# name: (the card's own name for it, what it does)
ACRONYMS = "Acronyms"
ACR = "acr:"
ACR_KEYS = {
    "add": ("enter", "The Decision Card's Main Button: Add to effort list (Fix the reading on a doubtful reading)"),
    "not": ("X", "Not a term: This effort (Not text on a doubtful reading)"),
    "review": ("R", "Tag: Author Review"),
    "fix": ("F", "Edit the find..."),
    "meanings": ("M", "Every meaning of the term"),
    "typed": ("T", "Type a meaning"),
    **{f"meaning{i}": (str(i), f"Meaning {i} on the Decision Card or in the define pass") for i in range(1, 6)},
    "none": ("0", "No meaning yet"),
    "acro": ("A", "It is: Acro."),
    "abb": ("B", "It is: Abb."),
    "unit": ("U", "It is: Unit"),
    "symbol": ("S", "It is: Symbol"),
    "skip": ("N", "Skip (on a part's or a doubtful reading's Decision Card)"),
    "only": ("K", "Only the part is the term (on a longer find's Decision Card)"),
    "fu_leave": ("", "First use: Deny, or Leave it as it is"),
    "fu_next": ("", "First use: the next finding"),
}
KEYS.update({ACR + n: (ACRONYMS, what, "") for n, (_c, what) in ACR_KEYS.items()})
# K1: as Windows has them; listed so a person knows them, never set here
FIXED = ((EVERYWHERE, "Ctrl+Z", "Undo the last change on the page"),
         (EVERYWHERE, "Enter, Esc, Tab, the arrows", "As in every Windows program"),
         (EVERYWHERE, "Ctrl+C, Ctrl+V, Ctrl+X, Ctrl+A", "Copy, paste, cut, select all"),
         ("Shred", "Ctrl+click", "Select several pieces"),
         (EVERYWHERE, "Alt+click", "With the Note this box open: point the note at a control"),
         ("Shred", "Delete, J, S, Shift+S, A, M, Shift+M, B, F, N, Q, T, O, H, 1 to 9, Alt+1 to Alt+9", "Shred's own keys"))
# Shred's own keys, made on its page (skqt/assign.py) for Place, Prove and the crosswalk: a key set for Shred, or for
# Everywhere, must not take one of them (review on PR 6). The keys a Piece types row gives are not known here.
SHRED_OWN = {"delete": "Clear the decision", "j": "Join", "s": "Split", "shift+s": "Extract", "a": "Ask a question",
             "m": "More", "shift+m": "Mark it M", "b": "More", "f": "For a requirement", "n": "Note", "q": "Question",
             "t": "Task", "o": "Structure", "h": "Heading", **{str(i): "A topic or a pass step" for i in range(1, 10)},
             **{f"alt+{i}": "One of the effort's own bins" for i in range(1, 10)}}
NEVER = {"ctrl+z", "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+a", "return", "enter", "esc", "escape", "tab", "backtab",
         "left", "right", "up", "down"}
_saved = {}            # name: key as the person set it ("" = no key)
_live = {}             # name: [QShortcut], to take a new key at once
_where = {"dir": None}


def _norm(seq):
    return " ".join(str(seq or "").split()).casefold().replace(" ", "")


def load(config_dir):
    """Read this PC's keys (at start, and in tests). Returns them."""
    _where["dir"] = config_dir
    try:
        with open(os.path.join(config_dir, FILE), encoding="utf-8") as f:
            got = json.load(f) or {}
    except (OSError, ValueError):
        got = {}
    _saved.clear()
    _saved.update({k: str(v) for k, v in (got.get("keys") or {}).items() if k in KEYS})
    return dict(_saved)


def _save():
    if not _where["dir"]:
        return
    p = os.path.join(_where["dir"], FILE)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"keys": _saved}, f, indent=1, sort_keys=True)
    os.replace(p + ".tmp", p)


def key(name):
    """The key a name has now ("" for none)."""
    return _saved[name] if name in _saved else KEYS[name][2]


def tip(name):
    """4.281.0: the words a hover adds for a key the person set (" Key: X."), or "" while it has none: a hover never
    names a key that does nothing."""
    k = key(name) if name in KEYS else ""
    return f" Key: {k}." if k else ""


def rows():
    """[(name, where, what, key, changed)] for the list, in KEYS' order."""
    return [(n, w, t, key(n), n in _saved and _saved[n] != d) for n, (w, t, d) in KEYS.items()]


def make(name, parent, fn, context=None):
    """The QShortcut of a name on parent, with its key now; it takes a new key when one is set."""
    from PySide6.QtGui import QKeySequence, QShortcut
    sc = QShortcut(QKeySequence(key(name)), parent)
    if context is not None:
        sc.setContext(context)
    sc.activated.connect(fn)
    _live.setdefault(name, []).append(sc)
    return sc


def _apply(name):
    from PySide6.QtGui import QKeySequence
    alive = []
    for sc in _live.get(name, []):
        try:
            sc.setKey(QKeySequence(key(name)))
            alive.append(sc)
        except RuntimeError:                         # its page is gone
            pass
    _live[name] = alive


def clash(name, seq):
    """The name that has this key where it would also act (the same page, or either is Everywhere), or None."""
    want = _norm(seq)
    if not want:
        return None
    w = KEYS[name][0]
    for n, (w2, _t, _d) in KEYS.items():
        if n != name and _norm(key(n)) == want and (w == w2 or EVERYWHERE in (w, w2)):
            return n
    return None


def why_not(name, seq):
    """Why a key cannot be set for this name, or "" when it can."""
    k = _norm(seq)
    if not k:
        return "Press a key."
    if k in NEVER:
        return f"{seq} stays as Windows has it."
    if k in SHRED_OWN and (KEYS[name][0] in ("Shred", EVERYWHERE)):
        return f"{seq} is already Shred's own key ({SHRED_OWN[k]}). Pick another."
    if "ctrl+" not in k and "alt+" not in k and not re.fullmatch(r"(shift\+)?f\d{1,2}", k) and KEYS[name][0] not in ("Shred", ACRONYMS):
        return "Here a key needs Ctrl or Alt with it, so typing is never taken. A key alone works only on Shred and Acronyms."
    return ""


def set_key(name, seq, move=False):
    """Give a name a key. Returns ("set", None), ("clash", other name: nothing changed unless move), or ("no", why).
    move: the other name gives the key up (it is left with none)."""
    why = why_not(name, seq)
    if why:
        return "no", why
    other = clash(name, seq)
    if other and not move:
        return "clash", other
    if other:
        _saved[other] = ""
        _apply(other)
    _saved[name] = str(seq)
    _apply(name)
    _save()
    return "set", other


def clear(name):
    _saved[name] = ""
    _apply(name)
    _save()


def reset():
    """Back to the starting keys."""
    names = list(_saved)
    _saved.clear()
    for n in names:
        _apply(n)
    _save()
