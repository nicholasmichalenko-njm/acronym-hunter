"""The pages Ctrl+K lists (4.357.0, pick I4 of the pressure test, his words 2026-12-27: "I4 Clean up Ctrl+K"): one line
for each page, in the words the menu, its tabs and its buttons use, with what it stands under before it ("Shred > Matrix").
An old name, or a key that only opens another page, has no line. A name typed in full comes first, then the names that
hold the words, then the pages that only mention them.

  pages(host, can)      [(name, what it is for, key)] in the menu's order; can(key) says whether a page opens now
  rank(name, words)     0 the name itself, 1 what stands under it, 2 it starts with the words, 3 it holds them, 4 only
                        what is said about it holds them

Text only (No AI); nothing leaves the PC."""
from .menudef import DETAIL, HEAD_OF, RAIL, RAIL_OF, SHOWN_AS, SWITCHER, TABS
from .pagetitles import TITLES
from .titlecase import tc

UNDER = " > "
# keys that open another page of this list (mainwin.go), or whose own lines are here already (team)
SAME = frozenset({"home", "dashboard", "setup", "structure", "layoutstd", "globalstd", "read", "shredreq", "ours", "lists", "evalcrit",
                  "subpass", "comppass", "delivpass", "schedule", "assignto", "linkcheck", "team"})
# the button or window a page opens from, where its title is another page's name
CALLED = {"prodstd": "Every Setting", "structpass": "From the Customer's Document",
          "verify": "Fix Text"}
SAYS = {"prodstd": "The full editor on this set: every value, table and part"}
# what a page with no tab of its own stands under, where the menu entry it lights is not enough
AT = {"formatstd": "prodstd", "pagenums": "prodstd", "prodstd": "prodstd", "templates": "tplsets",
      "record": "home", "exportall": "home", "training": "settings",
      "graphics": "drafts"}
VIEWS = {"prove": "matrix", "crosswalk": "matrix"}         # 4.363.0 (LU-4): a view of a page, listed under it
# 4.363.0: a page's old name has no line, but typing it finds the page that does its job now: {name: (that page, what opens)}
OLD = {"audit": ("audit", "audit"), "place": ("matrix", "place")}


def _entries():
    return [(k, t) for _g, items in RAIL for k, t in items]


def path(key):
    """[the menu entry, the tab, the page], as far as each has a name of its own."""
    names = dict(_entries())
    if key in VIEWS:
        return path(VIEWS[key]) + [TITLES[key][0]]
    head = HEAD_OF.get(key, key)
    entry = AT.get(key) or (head if head in names else RAIL_OF.get(key, head))
    out = [names[entry]] if entry in names else []
    tabs = dict(TABS.get(head) or [])
    if head not in names and tabs:                       # Check a Draft, Templates: pages with tabs, off the menu
        out.append(TITLES[head][0])
    tab = SHOWN_AS.get(key, key)
    if key in tabs or (tab in tabs and tab != head):
        out.append(tabs[tab if tab in tabs else key])
    if key not in tabs and key not in names:
        out.append(CALLED.get(key) or TITLES[key][0])
    elif key in CALLED:
        out.append(CALLED[key])
    return [x for i, x in enumerate(out) if i == 0 or x != out[i - 1]]


def name(key):
    """The line's words: "Shred > Matrix"."""
    return UNDER.join(tc(x) for x in path(key))


def _order():
    out = []
    for k, _t in _entries():
        inside = ["effortfmt", "setfmt", k] if k == "prodstd" else [t for t, _n in TABS.get(k) or [(k, "")]]
        out += [t for t in inside if t not in out]
        out += [p for h in inside for p, s in SHOWN_AS.items() if s == h and p not in out]
        out += [v for v, page in VIEWS.items() if page in inside]
        out += [p for p in DETAIL.get(k, ()) if p not in out]
        out += [p for p in TITLES if p not in out and AT.get(p, RAIL_OF.get(p)) == k and p not in dict(_entries())]
    out += [k for k, _t in SWITCHER]
    return out + [k for k in TITLES if k not in out]


def pages(host, can):
    """One line for each page that opens now. With an effort open, Formatting is the effort's own; with nothing open it is
    the first Global set's, which is what opens."""
    keys = [k for k in _order() if k in TITLES and k not in SAME and can(VIEWS.get(k, k))]
    ours = "effortfmt" in keys
    out = []
    for k in keys:
        if k == "setfmt" and ours:                       # another set's Formatting is opened from Template Sets
            continue
        said = "Formatting" if k in ("effortfmt", "setfmt") else name(k)
        out.append((said, SAYS.get(k) or TITLES[k][1], k))
    return out


def old_name(words):
    """(the page, what opens) when what was typed is a page's old name, or (None, None)."""
    return OLD.get(" ".join((words or "").casefold().split()), (None, None))


def rank(title, words):
    """How well a line's name answers what was typed (lower is better)."""
    q = " ".join((words or "").casefold().split())
    full = title.casefold()
    last = full.split(UNDER)[-1]
    if not q:
        return 0
    if q in (full, last):
        return 0
    if full.startswith(q + UNDER):
        return 1
    if last.startswith(q) or full.startswith(q):
        return 2
    return 3 if all(w in full for w in q.split()) else 4
