"""Pick letters on the Decision Card: keep any part of a find as the term (4.96.0, 4.188.1). The tick boxes under Add of
4.188.1 are the tabs under the term from 4.297.0 (skqt/parttabs.py). Rules only (No AI); nothing leaves the PC."""
import acrkeep as KP
import acrpages as AG

PICK = "Pick letters..."


def can_pick(s, t):
    """Pick letters... applies: a find still to decide with a part that can be kept."""
    d = s.results.get(t) or {}
    return bool(KP.can_keep(t) and AG.state_of(d) == "decide" and not d.get("tab"))   # 4.297.0: a part's tab: + Part does it


def pick(op, f, t):
    from . import acrkeepbar as KB
    return KB.open_pieces(op, f, t)
