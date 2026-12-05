"""The whole list checked against this PC's acronym database in one pass (4.120.0; his words, 2026-12-05: "cross ref
with a acronym database I have and suggest too"; claude/stationkeeper-acronyms-direction.md).

On the acronym page, under the filters, beside 3.88.0's "Add N with one customer definition":
- "Add N with one meaning in your database": still to decide, the database holds exactly one meaning, the customer does
  not spell it out (the customer's meaning wins), and no list or client meaning says otherwise. Each is added with that
  meaning; the link names the terms and the reason (suggest, never decide).
- "N meanings differ from your database": the terms whose meaning in the effort's list (or the customer's one meaning)
  is none of the database's. A click shows only those; "Show all" shows every row again. The card offers the database's
  meaning beside ours, as before (acrsuggest.suggestions).
Rules only (No AI); nothing leaves the PC."""
import html

import diag


def _names(terms):
    return html.escape(", ".join(terms[:6]) + (f" and {len(terms) - 6} more" if len(terms) > 6 else ""))


def one_database(page):
    import acrsuggest as AS
    from .acronympage import status_ok
    import app_gui as A
    s = page.session
    if s is None:
        return []
    return AS.one_database(s.results, lambda d: status_ok(d, "To decide", A.status_kind(d.get("status", ""))))


def differs(page):
    import acrsuggest as AS
    s = page.session
    return AS.differs_from_database(s.results) if s is not None else {}


def parts(page):
    """The links this adds to the line under the filters (rich text), and whether any shows."""
    out = []
    terms = one_database(page)
    if terms:
        out.append(f"<a href='adddb'>Add {len(terms)} with one meaning in your database: {_names(terms)}</a>"
                   "  <span style='color:gray'>(the customer does not spell them out, nothing that disagrees)</span>")
    if getattr(page, "only", None) is not None:
        out.append(f"<a href='all'>Show all</a>  <span style='color:gray'>(showing {len(page.only)} whose meaning "
                   "differs from your database)</span>")
    else:
        diff = differs(page)
        if diff:
            out.append(f"<a href='differ'>{len(diff)} meaning(s) differ from your database: {_names(sorted(diff))}</a>")
    return out


def act(page, href):
    """A link on the line was clicked."""
    if href == "add":
        return page.add_one_customer()
    if href == "adddb":
        s = page.session
        import acrsuggest as AS
        terms = one_database(page)
        for t in terms:
            s.add([t], AS.database_meaning(s.results[t]))
        diag.activity("acronym_one_database_added", n=len(terms))
        page.host.toast(f"{len(terms)} added with the meaning in your database.")
        page.fill()
        return terms
    if href == "differ":
        page.only = set(differs(page))
        diag.activity("acronym_differs_shown", n=len(page.only))
        page.fill()
        return sorted(page.only)
    if href == "all":
        page.only = None
        page.fill()
    return None
