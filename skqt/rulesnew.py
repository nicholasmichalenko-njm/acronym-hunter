"""The Global rule changes an effort has not taken, on its Rules page (4.371.0, D90; rulenew.py): a view tab, Changed in
Global, only while there is one; under the rule's value what the Global Standards say now; and in the side panel one
button for the rule and one for all of them. Nothing is taken until a button is pressed (his ST4 of 2026-11-14)."""
from PySide6.QtWidgets import QMessageBox

import diag
import rulenew as RN
from . import design as D


def build(view, lay):
    view.p_new = D.label("", None); view.p_new.setStyleSheet(f"color:{D.color('warn').name()}"); lay.addWidget(view.p_new)
    view.b_new = D.button("Use the Global Rule", None, lambda: take(view, [view.current["id"]] if view.current else []),
                          "This effort reads the rule as the Global Standards have it now")
    lay.addWidget(view.b_new)
    view.b_new_all = D.button("", "ghost", lambda: take(view), "This effort takes every rule changed on the Global Standards")
    lay.addWidget(view.b_new_all)
    view.newer = {}


def mark(view):
    """Each rule of an effort's list whose Global rule changed since; a Global rule the effort lacks joins the list."""
    try:
        view.newer = RN.changes(view.host.config_dir, view._ws()) if view._ws() is not None else {}
    except Exception:  # noqa: BLE001  the rules in force still show
        diag.swallowed()
        view.newer = {}
    for r in view.every:
        r["newer"] = (view.newer.get(r["id"]) or {}).get("said", "")
    for rid, c in view.newer.items():
        if c["row"] is not None:
            view.every.append(dict(c["row"], newer=c["said"], lacking=True, on=False, slides=None, set=False))


def show(view, r):
    """The panel's part for one rule."""
    on = bool(r is not None and view.scope == "effort" and r.get("newer"))
    for w in (view.p_new, view.b_new, view.b_new_all):
        w.setVisible(on)
    if not on:
        return
    name = view.host.effort_name or "This effort"
    n = len(view.newer)
    view.p_new.setText("The Global Standards have this rule now. " + f"{name} does not." if r.get("lacking") else
                       f"The Global Standards changed: {r['newer']}. {name} keeps its own until you take it.")
    view.b_new.setText("Add This Rule" if r.get("lacking") else "Use the Global Rule")
    view.b_new_all.setText(f"Take All {n} Changes")
    view.b_new_all.setVisible(n > 1)


def take(view, ids=None):
    """One rule, or every one (asked first)."""
    n = len(view.newer) if ids is None else len(ids)
    if not n:
        return 0
    name = view.host.effort_name or "this effort"
    if ids is None and QMessageBox.question(
            view, f"Take all {n} changes?", f"{name} takes every rule changed on the Global Standards. A value set for "
            f"{name} only stays as it is.", QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
        return 0
    got = RN.take(view.host.config_dir, view.host.ws, ids)
    diag.activity("rule_taken_from_global")
    view._done("taken", f"{got} rule{'s' if got != 1 else ''} taken from the Global Standards for {name}." if got else "Nothing was taken.")
    return got
