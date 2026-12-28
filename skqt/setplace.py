"""Whose template set the window is in (4.333.0, TS-2; claude/stationkeeper-template-sets-direction.md, his cards of
2026-12-22). The menu's Styles, Formatting and Quick Parts are the open effort's or program's own, under its name. A
Global set is opened from Template Sets, near Settings, and has the same three pages as tabs; the switch that every
standards page had from 4.175.0 is gone.

  opening(host, step)   before a page opens: with nothing open a page of a set is the first Global set's
  leave(host)           the Global set leaves view, and what was saved in it is shared
  open_set(host, sid)   a Global set's own pages
  title, crumb, lit     what the page is called, what is above its name, and the menu entry it lights

Rules only (No AI); nothing leaves the PC."""
import diag
import effortset as ES

KINDS = (("styles", "Styles"), ("prodstd", "Formatting"), ("designs", "Quick Parts"))     # the three pages of a set
# a page -> the one of the three it is part of (Page Layout is part of Formatting, 4.333.0)
PART_OF = {"styles": "styles", "prodstd": "prodstd", "setfmt": "prodstd", "effortfmt": "prodstd", "formatstd": "prodstd", "layoutstd": "prodstd", "pagenums": "prodstd",
           "designs": "designs", "qpstd": "designs"}
# the pages that make Word templates; reached from a set, never entries of the menu
MAKING = ("templates", "tplprofiles", "profiles")
NAMED = {"styles": "Styles", "prodstd": "Formatting Settings", "effortfmt": "Formatting", "formatstd": "Page Layout",
         "layoutstd": "Page Layout", "pagenums": "Page Numbers", "setfmt": "Formatting", "designs": "Quick Parts", "qpstd": "Quick Parts", "rules": "Rules"}


def effort_open(host):
    return bool(getattr(host, "effort_name", "")) and getattr(host, "ws", None) is not None and bool(ES.active())


def in_set(host, step=None):
    """A Global set is in view: its pages are the set's, not the effort's."""
    return ES.viewing_global() and (step is None or step in PART_OF or step in MAKING)


def entry(host, key):
    """The page a menu entry opens: Formatting is what the customer requires beside what the effort uses."""
    return "effortfmt" if key == "prodstd" and effort_open(host) and host.blocked("effortfmt") is None else key


def leave(host):
    """The Global set leaves view. Returns True when one was in view."""
    if not ES.view_global(False):
        return False
    __import__("skqt.globalview", fromlist=["x"]).share_now(host)            # what was saved there reaches everyone
    return True


def opening(host, step):
    """Before a page opens. With no effort or program open, a page of a set opens on the first Global set (a rule's link,
    Ctrl+K); the menu's own entries say that nothing is open instead (noeffort)."""
    if (step in PART_OF or step in MAKING) and not effort_open(host) and not ES.viewing_global():
        ES.view_global(True)
    if step == "setfmt" and not ES.viewing_global():
        ES.view_global(True)
    if step == "effortfmt" and ES.viewing_global():                          # the effort's own page
        leave(host)
    return step


def open_set(host, sid="", step="prodstd"):
    """A Global set's pages, on the one asked for."""
    was = ES.set_here() if ES.viewing_global() else None
    ES.view_global(True, sid)
    if was is not None and was != ES.set_here():
        __import__("skqt.globalview", fromlist=["x"]).share_now(host)
    diag.activity("template_set_opened")
    return host.go(front(step))


def front(step):
    """A Global set's page for one of the three (4.334.0): Formatting opens on its values; the full editor (prodstd) is
    a button there."""
    return "setfmt" if step == "prodstd" else step


def set_name(host):
    import globalsets as GSS
    return GSS.name_of(host.config_dir, ES.set_here()) or "Efforts"


def heading(host):
    """Over the three entries in the menu: the open effort's or program's name."""
    return f"{host.effort_name} Template" if effort_open(host) else "Template"


def shred_tab(host, step):
    """4.357.0 (I5, his words 2026-12-27: "Give Shred's four tabs their own titles"): a page that stands under one of Shred's
    other tabs (Matrix, Outline, Setup, and what opens from them), while Shred is a pillar here (never in a program)."""
    from .menudef import HEAD_OF, SHOWN_AS
    if HEAD_OF.get(step) != "assign" or __import__("skqt.programsview", fromlist=["x"]).hidden_head(host, "assign"):
        return ""
    tab = SHOWN_AS.get(step, step)
    return "" if tab == "assign" else tab


def title(host, step, t):
    if shred_tab(host, step) == step:
        from .menudef import TABS
        return dict(TABS["assign"])[step]
    if in_set(host, step):
        return set_name(host) if step in ("styles", "setfmt", "designs") else f"{set_name(host)} {NAMED.get(step, t)}"
    if effort_open(host) and step in NAMED and not (step == "rules" and ES.viewing_global()):
        return f"{host.effort_name} {NAMED[step]}"
    return "Rules for Every Effort and Program" if step == "rules" and ES.viewing_global() else t


def crumb(host, step, was):
    if in_set(host, step):
        return "Template Sets"
    if shred_tab(host, step):
        return "Shred"
    return heading(host) if step in PART_OF or step in MAKING else was


def lit(host, step, key):
    """The menu entry a page lights: a Global set's pages light Template Sets."""
    return "tplsets" if in_set(host, step) else key
