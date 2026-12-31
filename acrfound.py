"""Found in: where each term on the effort's list comes from (4.121.0; claude/stationkeeper-acronyms-direction.md, AC1).

One list, three sources. A term is marked Customer when the customer's documents use it (the Head start scan), Our text
when a volume's draft uses it in its running text, and Our figure when a figure inside a volume's draft uses it (the
last Check the drafts of each volume). A term our drafts do not use is a known meaning: shown in grey on The list until
a draft uses it, never in a final table on its own (direction, His to decide 3).

marks(s) -> {term: {"customer": bool, "text": {volume: n}, "figure": {volume: [figure names]}}}
label(m) -> "Customer · Our text (Volume 1: 3) · Our figure (Volume 1: Figure 3-2)"
known(m), only_customer(m), only_figure(m), differs(s, term, definition)
record(ws, volume, report): what one volume's check found, kept with the effort (the volume's entries are replaced,
so a term the draft no longer uses is no longer marked for it).
The effort's acronym workbook is not changed: its own Found in column (the files) stays as it is, and the macros read
the list by its column names. Rules only (No AI); nothing leaves the PC."""
import re
from counted import s as _pl

TEXT_KEY, FIG_KEY = "acronym_volume_use", "acronym_figure_use"
CUSTOMER, TEXT, FIGURE = "Customer", "Our text", "Our figure"
FILTERS = ("Found anywhere", "Only in the customer's documents", "Only in figures", "Meanings differ",
           "Known meanings (not in our drafts)")


def record(ws, volume, report):
    """Keep one volume's check: its terms in the running text and in its figures. The volume's earlier entries go."""
    if ws is None or report is None:
        return False
    text = {t: dict(v) for t, v in (ws.get(TEXT_KEY, {}) or {}).items()}
    figs = {t: dict(v) for t, v in (ws.get(FIG_KEY, {}) or {}).items()}
    for store in (text, figs):
        for t in list(store):
            store[t].pop(volume, None)
            if not store[t]:
                del store[t]
    for t, n in (report.get("use") or {}).items():
        text.setdefault(t, {})[volume] = n
    for t, n in (report.get("unlisted_use") or {}).items():   # WF5 (4.167.2): a term added from Our drafts reads the draft
        text.setdefault(t, {}).setdefault(volume, n)
    for u in ((report.get("figures") or {}).get("unlisted") or []):
        figs.setdefault(u["term"], {}).setdefault(volume, [str(u["where"]).removeprefix("In ")] if u.get("where") else ["1 figure use"])
    where = ((report.get("figures") or {}).get("where") or {})
    for t, n in ((report.get("figures") or {}).get("use") or {}).items():
        figs.setdefault(t, {})[volume] = list(where.get(t) or []) or [f"{n} figure use{_pl(n)}"]
    ws.set(TEXT_KEY, text)
    ws.set(FIG_KEY, figs)
    return True


def _customer(s, term):
    d = (getattr(s, "results", None) or {}).get(term)
    if not d or d.get("excluded"):
        return False
    if d.get("customer_definitions"):
        return True
    try:
        got = s.found_in(d)
    except Exception:                                           # noqa: BLE001
        got = ""
    if got in ("Customer", "Both"):
        return True
    if got:                                                     # the effort knows its documents: Internal only
        return False
    locs = [l for l in d.get("locations", []) if l and not str(l).startswith("Added manually")]
    return bool(locs) and not d.get("from_drafts")


def marks(s, terms=None):
    ws = getattr(s, "ws", None)
    text = (ws.get(TEXT_KEY, {}) if ws is not None else {}) or {}
    figs = (ws.get(FIG_KEY, {}) if ws is not None else {}) or {}
    if terms is None:
        L = getattr(s, "effort", None)
        terms = list(L.order) if L is not None else []
    return {t: {"customer": _customer(s, t), "docs": docs_of(s, t), "text": dict(text.get(t) or {}),
                "figure": dict(figs.get(t) or {})} for t in terms}


def docs_of(s, term):
    """4.187.9 (his words, 2026-12-14 14:26 MT: "the found in column says customer and thats wrong. It should say the
    document name there"): the customer documents a term was found in, by name, in the order found."""
    d = (getattr(s, "results", None) or {}).get(term) or {}
    out = []
    for loc in d.get("locations", []) or []:
        loc = str(loc or "")
        if not loc or loc.startswith(("Added manually", "From our drafts")):
            continue
        m = re.match(r"(.+?\.[A-Za-z0-9]{2,5})(?=\s|$|\s*\()", loc)
        name = (m.group(1) if m else loc.split(" (")[0]).strip()
        if name and name not in out:
            out.append(name)
    return out


def label(m):
    if not m:
        return ""
    docs = m.get("docs") or []
    parts = [(", ".join(docs[:3]) + (f" and {len(docs) - 3} more" if len(docs) > 3 else "")) if docs else CUSTOMER] if m.get("customer") or docs else []     # 4.378.0 (D48, 5): a document with no type is named too
    if m.get("text"):
        parts.append(f"{TEXT} (" + ", ".join(f"{v}: {n}" for v, n in sorted(m["text"].items())) + ")")
    if m.get("figure"):
        parts.append(f"{FIGURE} (" + ", ".join(f"{v}: {', '.join(f)}" for v, f in sorted(m["figure"].items())) + ")")
    return " · ".join(parts)


def known(m):
    """A known meaning: on the list, not used in our drafts (text or figures)."""
    return not (m or {}).get("text") and not (m or {}).get("figure")


def only_customer(m):
    return bool((m or {}).get("customer")) and known(m)


def only_figure(m):
    return bool((m or {}).get("figure")) and not (m or {}).get("text")


def _norm(x):
    return re.sub(r"[^a-z0-9]+", " ", str(x or "").casefold()).strip()


def differs(s, term, definition):
    """The customer's documents spell the term out, and none of their meanings is the list's (case, hyphens and
    punctuation are not a difference). A list term with no meaning yet differs from nothing."""
    d = (getattr(s, "results", None) or {}).get(term) or {}
    cust = [c for c in d.get("customer_definitions") or [] if c]
    mine = _norm(definition)
    if not mine or not cust or mine.startswith("multiple"):
        return False
    return all(_norm(c) != mine for c in cust)


def keep(f, m, s=None, term="", definition=""):
    """True when a term with marks m passes the filter f (one of FILTERS)."""
    if f == FILTERS[1]:
        return only_customer(m)
    if f == FILTERS[2]:
        return only_figure(m)
    if f == FILTERS[3]:
        return differs(s, term, definition)
    if f == FILTERS[4]:
        return known(m)
    return True
