"""How the Rules page narrows its list (RC1 of claude/stationkeeper-rules-direction.md, his card of 2026-12-20 18:36 MT,
"Views, sections, search, chips"): view tabs with counts, sections and their categories down the left, one search, one
Filter (From, Applies, Affects, Required) whose values show counts and grey out at zero, and the filters applied shown
as removable chips. OR inside a group, AND across groups. The page (skqt/rulesone.py) holds a state; everything here is
plain data so the counts can be checked without a window. Rules only; nothing leaves the PC."""
import ruleguard as RG
import ruleset as RS

ALL, SET, NEWER, BREAKS, PLV = "all", "set", "newer", "breaks", "pl"      # NEWER: 4.371.0 (D90), rulenew
VIEWS = ((ALL, "All rules"), (SET, "Set for {effort}"), (NEWER, "Changed in Global"), (BREAKS, "Breaks a customer limit"), (PLV, "Page-limited"))
STD_VIEWS = (ALL, PLV)                                  # the Global Standards: no effort to set or break a limit
FROM = ("Chicago", RS.PLAIN, RS.STE, RS.NIST, RS.GPO, RS.SHIPLEY, RS.OURS)   # 4.271.0: each rule names its guide
FACETS = (("from", "From", FROM), ("applies", "Applies", RG.APPLIES),
          ("affects", "Affects", RS.AFFECTS), ("strength", "Required", RG.STRENGTHS))
FACET_NAME = {k: n for k, n, _v in FACETS}
NAV_ALL = "all"


def new_state():
    return {"view": ALL, "nav": NAV_ALL, "q": "", "f": {k: [] for k, _n, _v in FACETS}}


def applies_tag(r):
    """The Applies tag in the list and the filter: a rule with a page-limited value counts as Page-limited (RC2)."""
    return RG.PL if r.get("pl_key") and r.get("applies") == RG.ALWAYS else r.get("applies", RG.ALWAYS)


def values(r, key):
    if key == "from":
        sh = r.get("shown") or ""
        return [next((g for g in FROM if g != RS.OURS and sh.startswith(g)), RS.OURS)]
    if key == "applies":
        return [applies_tag(r)]
    if key == "affects":
        return list(r.get("affects") or ())
    return [r.get("strength", RG.SHOULD)]


def in_view(r, view):
    if view == NEWER:
        return bool(r.get("newer"))
    if r.get("lacking"):                                # a Global rule this effort does not have yet
        return False
    if view == SET:
        return bool(r.get("set"))
    if view == BREAKS:
        return bool(r.get("breaks"))
    if view == PLV:
        return applies_tag(r) == RG.PL
    return True


def in_nav(r, nav):
    if nav == NAV_ALL:
        return True
    sec = r.get("section") or RS.section(r)
    if nav.startswith("s:"):
        return sec == nav[2:]
    return nav == f"c:{sec}/{r['group']}"


def _found(r, q):
    q = (q or "").strip().casefold()
    if not q:
        return True
    hay = " ".join(str(x) for x in (r.get("text"), r.get("group"), r.get("label"), r.get("shown"), r.get("example"),
                                     r.get("shown_value"), RS._show(r.get("value")))).casefold()
    return all(w in hay for w in q.split())


def match(r, st, skip=None):
    """True when a rule passes the view, the search and every Filter group but skip (the left nav is apart)."""
    if not in_view(r, st["view"]) or not _found(r, st["q"]):
        return False
    for k, chosen in st["f"].items():
        if k == skip or not chosen:
            continue
        if not any(v in chosen for v in values(r, k)):
            return False
    return True


def shown(rules, st):
    return [r for r in rules if match(r, st) and in_nav(r, st["nav"])]


def view_counts(rules):
    return {v: sum(1 for r in rules if in_view(r, v)) for v, _n in VIEWS}


def nav_rows(rules, st):
    """[(nav id, name, count, is section)]: All sections, each section, and the open section's categories. The counts
    follow the view, the search and the filters."""
    matched = [r for r in rules if match(r, st)]
    out = [(NAV_ALL, "All sections", len(matched), True)]
    nav = st["nav"]
    for sec in RG.SECTIONS:
        inside = [r for r in matched if (r.get("section") or RS.section(r)) == sec]
        out.append(("s:" + sec, sec, len(inside), True))
        if nav == "s:" + sec or nav.startswith(f"c:{sec}/"):
            groups = []
            for r in rules:
                if (r.get("section") or RS.section(r)) == sec and r["group"] not in groups:
                    groups.append(r["group"])
            out += [(f"c:{sec}/{g}", g, sum(1 for r in inside if r["group"] == g), False) for g in groups]
    return out


def facet_counts(rules, st):
    """{facet: [(value, count)]}: how many rules each value would show with everything else as it is."""
    out = {}
    for k, _n, vals in FACETS:
        pool = [r for r in rules if match(r, st, skip=k) and in_nav(r, st["nav"])]
        out[k] = [(v, sum(1 for r in pool if v in values(r, k))) for v in vals]
    return out


def chips(st):
    """[(facet key, "From: Chicago or Ours")] one chip per Filter group in use."""
    return [(k, f"{FACET_NAME[k]}: " + " or ".join(st["f"][k])) for k, _n, _v in FACETS if st["f"][k]]


def toggle(st, key, value):
    have = st["f"][key]
    st["f"][key] = [x for x in have if x != value] if value in have else have + [value]
    return st


def clear(st):
    keep_nav = st["nav"]
    st.update(new_state())
    st["nav"] = keep_nav
    return st


def busy(st):
    """True when anything narrows the list (a chip, a search, a view other than All rules)."""
    return bool(st["q"].strip() or any(st["f"].values()) or st["view"] != ALL)
