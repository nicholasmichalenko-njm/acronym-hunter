"""The matrix's two layouts kept apart, and supporting text in its leads' sections (4.187.5, Matrix walk 1; split from
matrixdesign so that file stays in its size). Standard library only."""
import compliance as C
import setupdoc as SD

LEFT = "matrix_design_left"                         # MX6: the design of the layout last left, by layout


def other_layout(M, left, layout):
    """The matrix switched to layout from the design left: left is kept for when that layout is chosen again, and the
    design returned is layout's own kept one, else (the first time) its own columns, as since 3.35.0."""
    import matrixdesign as MD
    kept = SD.setup_of(M).setdefault(LEFT, {})
    if isinstance(left, dict) and left.get("layout"):
        kept[left["layout"]] = MD.clean(left)
    own = kept.get(layout)
    d = dict(own) if isinstance(own, dict) and own.get("layout") == layout else dict(MD.default(layout))
    d["view"] = (left or {}).get("view")
    return MD.clean(d)


def support_in_leads(M, secmap):
    """MX2: supporting text with no section of its own is in its leads' sections (leads kept and not left out), as in
    the sentence layout; secmap is {section label: [pieces]}, added to."""
    by = {it.get("id"): it for it in M.items}
    for it in M.items:
        if it.get("decision") != "Context" or it.get("left_out") or SD.item_sections(M, it):
            continue
        got = []
        for h in C.cf_ids(it.get("context_for", "")):
            host = by.get(h)
            if host is not None and host.get("decision") == "Keep" and not host.get("left_out"):
                got += [lab for lab in SD.item_sections(M, host) if lab not in got]
        for lab in got:
            secmap.setdefault(lab, []).append(it)
