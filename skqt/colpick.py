"""Hide and show a table's columns (4.167.4, SF12).

His words, 2026-12-08 (hands-on sign-off of acronyms): "I want to be able to hide and reveal the columns but the scroll
left and right is making it hard to move quickly." Right-click a column heading: each column with a tick; untick to
hide it, tick to show it again; Show the usual columns puts back the ones the table opens with. What is shown is kept
on this PC (settings, "columns_<name>"). The table never scrolls sideways: the column that names the row
(or the last one shown) takes the room left.
Nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMenu

import diag
from . import nameroom

USUAL = "Show the usual columns"


def _key(name):
    return f"columns_{name}"


def _saved(name):
    try:
        import app_gui as A
        got = (A.load_settings() or {}).get(_key(name))
        return set(got) if isinstance(got, list) else None
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return None


def _save(name, shown):
    try:
        import app_gui as A
        st = A.load_settings() or {}
        st[_key(name)] = sorted(shown)
        A.save_settings(st)
    except Exception:  # noqa: BLE001
        diag.swallowed()


def shown(table):
    return [c for c in range(table.columnCount()) if not table.isColumnHidden(c)]


def apply(table, cols, room=None):
    """Show only cols (at least one); one of them stretches, so nothing scrolls sideways: the column that names the row
    (room, kept for the next time; 4.309.0), or the last one shown."""
    cols = [c for c in cols if 0 <= c < table.columnCount()] or [0]
    hh = table.horizontalHeader()
    if room is not None:
        table.col_room = room
    room = getattr(table, "col_room", None)
    for c in range(table.columnCount()):
        table.setColumnHidden(c, c not in cols)
    nameroom.give(table, (room if room in cols else max(cols),))
    hh.setMinimumSectionSize(40)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    return cols


def install(table, name, usual, room=None):
    """Right-click a heading to hide or show columns. usual: the columns the table opens with. Returns what shows."""
    table.col_usual, table.col_name = list(usual), name
    hh = table.horizontalHeader()
    hh.setContextMenuPolicy(Qt.CustomContextMenu)
    hh.customContextMenuRequested.connect(lambda pos: menu(table, hh.mapToGlobal(pos)))
    saved = _saved(name)
    return apply(table, sorted(saved) if saved else list(usual), room)


def menu(table, at=None, run=True):
    m = QMenu(table)
    now = set(shown(table))
    for c in range(table.columnCount()):
        it = table.horizontalHeaderItem(c)
        a = m.addAction(it.text() if it is not None else str(c))
        a.setCheckable(True); a.setChecked(c in now)
        a.triggered.connect(lambda on, c=c: toggle(table, c, on))
    m.addSeparator()
    m.addAction(USUAL).triggered.connect(lambda: usual(table))
    if run and at is not None:
        m.exec(at)
    return m


def toggle(table, col, on):
    now = set(shown(table))
    now = (now | {col}) if on else (now - {col})
    if not now:
        return shown(table)
    got = apply(table, sorted(now))
    _save(table.col_name, got)
    diag.activity("columns_changed", n=len(got))
    return got


def usual(table):
    got = apply(table, table.col_usual)
    _save(table.col_name, got)
    return got
