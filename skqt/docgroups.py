"""Documents: packages as groups, and a document's versions under it (4.25.4; the Documents board 2026-11-12, step D).

Once the effort has an amendment, the list is in groups: As issued, each amendment in the order issued, then Internal.
A group's line names it and counts its documents. A document with more than one version shows its earlier versions on
lines under it (newest first); a click on one selects the document. With Find in use the groups are off, so the hits
read as one list. The package is set on the row: right-click > Package. Rules only; nothing leaves the PC.

4.84.0 (step I2): once a document has a release (Part of and Arrived as, set in Add documents), the groups are the
releases ("Solicitation: Amendment 0002", with its date), oldest first, after As issued and any amendment added before.
Right-click > Arrived as (was Package: Part of is now the package's name) lists the same. Files whose release was said
in Add documents are not asked about again.

4.85.0 (step I3): a document marked no longer in force (from the summary after an add) says so on its row, with the
release, and right-click > Back in force undoes it.

4.86.0 (step I4): the group line of the release that brought a package's Section J says how many of the attachments it
lists are in the package ("Section J: 13 of 14 here"; the missing ones on hover).

4.87.0: right-click a group line: Cancelled and re-issued... (skqt/reissue.py). A cancelled package's lines say so, muted
("Cancelled, re-issued as Solicitation (re-issued)"), and the same right-click says Not cancelled."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

import diag
import docpackages as DP
import ourcopy as OC


def rows(page, docs):
    """[("group", key, name, n) | ("doc", d) | ("version", d, v)] in the order shown."""
    from . import dochub as DH
    lib = page.lib
    out = []
    grouping = DP.has_groups(lib) and not page.search.text().strip()
    top, ours = OC.split(docs)                                 # 4.377.0: our copy goes right under the customer's file, in its group
    groups = DP.grouped(lib, top) if grouping else [("", "", top)]
    for k, n, mine in groups:
        if grouping:
            out.append(("group", k, n, len(mine)))
        for d in (x for own in mine for x in (own, ours.get(own["id"])) if x is not None):
            out.append(("doc", d))
            vs = d.get("versions") or []
            for v in reversed(vs[:-1]) if DH.is_open(page, d) else ():   # 4.170.0 (DH1): behind the row's arrow
                out.append(("version", d, v))
    return out


def _sent(page):
    """The drafts that were submitted (4.361.0, G8)."""
    import effortrec as R
    import postsub as PS
    return PS.sent(R.Record(page.host.ws.root)) if page.host.ws is not None else {}


def fill(page, docs, item):
    from . import design as D
    from . import docfocus as DF
    from . import dochub as DH
    t = page.table
    rs, page.sent = rows(page, docs), _sent(page)
    t.clearSpans()
    t.setRowCount(len(rs))
    ncol = len(DF.COLUMNS)
    sj = sectionj_lines(page.lib) if any(row[0] == "group" for row in rs) else {}
    import docreissue as DR
    for r, row in enumerate(rs):
        if row[0] == "group":
            k, name, n = row[1:]
            when = DP.date_of(page.lib, k) if k else ""
            gone = DR.group_note(page.lib, k) if page.lib is not None else None      # 4.87.0
            it = item(f"{name}   ·   " + (f"{when}   ·   " if when else "") + f"{n} document" + ("" if n == 1 else "s")
                      + (f"   ·   {sj[k][0]}" if k in sj and not gone else "") + (f"   ·   {gone[0]}" if gone else ""))
            if k in sj and sj[k][1] and not gone:
                it.setToolTip(sj[k][1])
            it.setData(Qt.UserRole + 1, k)                    # 4.87.0: the group's key, for its right-click
            if gone:
                it.setToolTip(gone[1]); it.setForeground(D.color("muted"))
            f = it.font(); f.setWeight(QFont.DemiBold); it.setFont(f)
            it.setFlags(Qt.ItemIsEnabled)
            it.setBackground(D.color("surface2"))
            t.setItem(r, 0, it)
            for c in range(1, ncol):
                t.setItem(r, c, item(""))
                t.item(r, c).setFlags(Qt.ItemIsEnabled)
            t.setSpan(r, 0, 1, ncol)
        elif row[0] == "doc":
            DF.fill_row(page, r, row[1], None, None, item)
            DH.mark_row(page, r, row[1])                  # 4.170.0 (DH1): the arrow for its older versions
        else:
            DH.version_row(page, r, row[1], row[2], item, ncol)   # indented, grey, Compare with the one after it
    DH.fill_foot(page, sum(1 for row in rs if row[0] == "doc"))
    return len(rs)


def sectionj_lines(lib):
    """4.86.0: {group key: (short words, what is missing)} for each package whose Section J was read."""
    import sectionj as SJ
    out = {}
    if lib is None:
        return out
    try:
        for part in DP.package_names(lib):
            r = SJ.check(lib, part)
            if r:
                out.setdefault(DP.of(lib, r["doc"]), (SJ.short(r), SJ.missing_text(r) or SJ.line(r)))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return out


def set_package(page, key, ids=None):
    """Put the selected documents in a package."""
    lib = page.lib
    ids = [i for i in (ids or page.selected_ids()) if i]
    n = DP.set_package(lib, ids, key) if lib is not None else 0
    if n:
        diag.activity("documents_package_set", n=n)
        page.fill()
        page.host.toast(f"{n} document" + ("" if n == 1 else "s") + " in " + dict(DP.packages(lib))[key])
    return n


def back_in_force(page, doc_id):
    """4.85.0: a document marked no longer in force with a release is in force again, with the purpose it had."""
    ok = DP.back_in_force(page.lib, page.effort_rec(), doc_id)
    if ok:
        diag.activity("documents_back_in_force", n=1)
        page.fill()
        page.host.toast("Back in force")
    return ok


def new_in(lib, made):
    """Of what was just added [(document, version)]: the customer's new documents (not a new version of one already in,
    not an amendment) with no package set, once the effort has an amendment."""
    if lib is None or not DP.amendments(lib):
        return []
    out = []
    for d0, _v in made or []:
        d = lib.doc(d0["id"]) or d0                  # the page's own copy (the add ran on another)
        if (d.get("category", "customer") in DP.CUSTOMER_SIDE and not DP.is_amendment(d) and not d.get("package")
                and not DP.first_release(d) and len(d.get("versions") or []) == 1 and d not in out):
            out.append(d)
    return out


def ask_package(page, made, package=None):
    """4.29.1 (Nicholas 2026-11-13 answer 5): files added after an amendment is in: ask once which package brought them.
    The amendment just added with them is offered first, else the latest. package (tests): the key, no question.
    Returns how many were put in a package (0: As issued, or nothing to ask)."""
    lib = page.lib
    docs = new_in(lib, made)
    if not docs:
        return 0
    packs = DP.packages(lib)
    if package is None:
        from PySide6.QtWidgets import QInputDialog
        just = [d["id"] for d, _v in made if DP.is_amendment(d) and d["id"] in dict(packs)]
        first = just[-1] if just else packs[-1][0]
        names = [n for _k, n in packs]
        n = len(docs)
        got, ok = QInputDialog.getItem(page, "Which package brought these?",
                                       (f"{docs[0]['name']} is new." if n == 1 else f"{n} documents are new.")
                                       + " Which package brought " + ("it" if n == 1 else "them") + "?",
                                       names, [k for k, _n in packs].index(first), False)
        if not ok:
            return 0
        package = packs[names.index(got)][0]
    if package == DP.ISSUED:
        return 0
    return set_package(page, package, [d["id"] for d in docs])


def shred_words(host):
    """4.356.0 (E24): {file: its words as Shred shows them}, so the search finds a scan by what a person reads there."""
    more = {}
    for it in (host.review.M.items if getattr(host, "review", None) is not None else ()):
        more.setdefault(it.get("file", ""), []).append(it.get("text", ""))
    return more
