"""Formatting's App lines (4.299.0, BD-B; donelist.py): an Audit's findings put on the line each belongs to, and the check no
tool had: a draft's fonts, sizes, spacing and margins against the customer's own rules (Shred's Format rows), in the body
and in tables. Audit checks our standard; this one asks only whether the customer's rule is broken, so larger type or
wider margins pass.

lines(check) -> {line: {"left"}}: the lines of one audited file; a part Audit could not read leaves its lines out
customer(path, rows) -> None (no customer rule) or [{"scope", "what", "says"}]; raises when the file cannot be read
pages(ws, path, rows) -> the page limit line, from the last Submission Check's count of the final PDF
Rules only (No AI); the file is read, never changed; nothing leaves the PC."""
import copy, os, re

import subreq as SR

RULES = {   # RULE_TEXT's codes (prodfix). Not here: styles only defined and never used, tables, terms and graphics
    "styles": ("S1", "S4", "S5", "S6", "F1", "F2", "F1s", "F2s", "L1", "L2", "L4", "L6", "RU4"),
    "captions": ("C1", "C2", "C3", "C4", "C5", "C6", "C7"),
    "xrefs": ("X1", "X2", "X3"),
    "headers": ("P4", "P8", "P10", "P11", "RU1", "RU3", "RU7"),
    "numbering": ("P1", "P2", "P5", "P6", "P7", "P14", "P15", "P16"),
    "toc": ("T1", "T2", "T3", "T4", "T5", "T6", "T7")}
_UNREAD = {"Captions and references": ("captions", "xrefs", "toc"), "Pages and sections": ("headers", "numbering"), "Lists could": ("styles",),
           "Fonts could": ("styles",), "Styles could": ("styles",), "Style definitions": ("styles",), "List numbering": ("styles",)}
SPACED = {"single": 1.0, "1.5": 1.5, "double": 2.0}
CLOSE = 0.02                                             # rounding in a Word file is not a broken rule


def lines(chk):
    if chk.error and not chk.findings:
        return {}
    gone = {line for words, ls in _UNREAD.items() if words in chk.error for line in ls}
    return {line: {"left": sum(1 for f in chk.findings if f["rule"] in rules)} for line, rules in RULES.items() if line not in gone}


# ------------------------------------------------------------------ the customer's own rules
def rules_of(rows):
    """{(scope, what): (the value, the customer's words)}"""
    import effortformat as EF
    rows = SR.holding(rows)                              # 4.303.0 (SF-1): a rule only read holds nothing
    got, out = EF.rfp(rows), {}
    for key, at in (("body_font", ("body", "font")), ("body_size", ("body", "size")), ("table_font", ("table", "font")),
                    ("table_size", ("table", "size")), ("caption_size", ("caption", "size"))):
        if key in got:
            out[at] = got[key]
    sides = {k: got["margin_" + k][0] for k in ("top", "bottom", "left", "right") if "margin_" + k in got}
    if sides:
        out[("page", "margins")] = (sides, got["margin_top"][1])
    for r in rows:
        subj, val = r.get("subject", ""), str(r.get("value") or "")
        if r.get("kind") != "Format" or not val:
            continue
        words = f"{subj}: {val}"
        if subj in ("Line spacing", SR.LINES_TABLES):
            low = val.lower()
            n = next((v for k, v in SPACED.items() if k in low), None) or next((float(x) for x in re.findall(r"\b[12](?:\.\d+)?\b", low)), None)
            if n:
                out[("table" if subj == SR.LINES_TABLES else "body", "line spacing")] = (n, words)
        elif subj == SR.BETWEEN:
            m = re.search(r"\d+(?:\.\d+)?", val)
            if m:
                out[("body", "space between paragraphs")] = (float(m.group(0)), words)
    return out


def _spacing(S, p, NS, q, tsid):
    """(line, line rule, before, after) in effect on a paragraph: its own, its style's, its table style's, the file's."""
    ps = p.find("w:pPr/w:pStyle", NS)
    sid = ps.get(q("val")) if ps is not None else S.default_para
    layers = [p.find("w:pPr/w:spacing", NS)] + [S.by_id[k].find("w:pPr/w:spacing", NS) for k in S.chain(sid) + (S.chain(tsid) if tsid else [])]
    layers.append(S.root.find("w:docDefaults/w:pPrDefault/w:pPr/w:spacing", NS))

    def first(name):
        return next((x.get(q(name)) for x in layers if x is not None and x.get(q(name))), None)
    return float(first("line") or 240), first("lineRule") or "auto", float(first("before") or 0) / 20, float(first("after") or 0) / 20


def customer(path, rows, std=None):
    want = rules_of(rows)
    if not want:
        return None
    from prodengine.engine.pkg import NS, Package
    from prodengine.engine.ordered import q
    from prodengine.pe import fonts as F, sections as S
    import prodrules as PRL
    with open(path, "rb") as f:
        pkg = Package.from_bytes(f.read(), os.path.basename(path))
    std = PRL.engine_ready(copy.deepcopy(std or PRL.COMPANY))
    hits = {}                                            # (scope, what) -> {what it is: characters}

    def hit(at, value, n):
        hits.setdefault(at, {}).setdefault(value, 0)
        hits[at][value] += n
    sizes = {}                                           # paragraph -> its largest size, for a line height set in points
    for r in F.scan(pkg, std):
        at = "body" if r.scope == "body" else r.scope
        size, face = want.get((at, "size")), want.get((at, "font"))
        if size and r.size + CLOSE < float(size[0]):
            hit((at, "size"), f"{r.size:g} pt", r.chars)
        if face and r.font.casefold() not in f"{face[0]} | {face[1]}".casefold():     # 4.303.0: any face of the customer's list
            hit((at, "font"), r.font, r.chars)
        if r.scope in ("body", "table"):
            p = next(r.el.iterancestors(q("p")), None)
            was = sizes.get(p, (r.scope, 0, 0))
            sizes[p] = (r.scope, max(was[1], r.size), was[2] + r.chars)
    styles = F.Styles(pkg)
    after = {}
    for p, (scope, size, n) in sizes.items():
        tbl = next(p.iterancestors(q("tbl")), None)
        ts = tbl.find("w:tblPr/w:tblStyle", NS) if tbl is not None else None
        line, rule, before, below = _spacing(styles, p, NS, q, ts.get(q("val")) if ts is not None else None)
        after[p] = (before, below)
        w = want.get((scope, "line spacing"))
        if w:
            has = line / 240 if rule == "auto" else line / 20 / (size * 1.15) if rule == "exact" else w[0]   # at least: never closer
            if has + CLOSE < w[0]:
                hit((scope, "line spacing"), f"{line / 240:g} lines" if rule == "auto" else f"exactly {line / 20:g} pt", n)
    w = want.get(("body", "space between paragraphs"))
    if w:
        for p, (scope, _size, n) in sizes.items():
            nxt = p.getnext()
            if scope == "body" and nxt in after and sizes[nxt][0] == "body":
                gap = max(after[p][1], after[nxt][0])        # Word uses the larger of the two
                if gap + CLOSE < w[0]:
                    hit(("body", "space between paragraphs"), f"{gap:g} pt", n)
    w = want.get(("page", "margins"))
    if w:
        for s in S.map_sections(pkg, std).sections:
            for side, least in w[0].items():
                if s.margins[side] + CLOSE < least:
                    hit(("page", "margins"), f"{side} {s.margins[side]:g} in", 0)
    name = {"body": "Body text", "table": "Table text", "caption": "Captions", "page": "Pages"}
    out = []
    for at, by in hits.items():
        has = ", ".join(f"{v}" + (f" ({n:,} characters)" if n else "") for v, n in sorted(by.items(), key=lambda x: -x[1])[:4])
        out.append({"scope": at[0], "what": at[1], "says": f"{name[at[0]]}, {at[1]}: {has}. The customer says {want[at][1]}."})
    return out


# ------------------------------------------------------------------ pages
def pages(ws, path, rows):
    import finalcheck as FC
    limit, _subj = FC.limit_for(rows, os.path.splitext(os.path.basename(path))[0])
    if not limit:
        return {"none": "No page limit"}
    last = (ws.get("final_last") if ws is not None else None) or {}
    r = next((r for r in last.get("reports") or [] if os.path.normcase(r.get("docx") or "") == os.path.normcase(path)), None)
    if r is not None and r["volume"] not in FC.changed(last):
        x = next((x for x in r["lines"] if x["check"] == "Pages against the limit"), None)
        m = re.match(r"(\d+) of \d+ pages counted", (x or {}).get("detail") or "")
        if m:
            n = int(m.group(1))
            over = max(0, n - limit)
            return {"left": over, "detail": (f"{over} over: " if over else "") + f"{n} of {limit} pages"}
    return {"left": 1, "detail": f"Limit {limit}, not counted yet"}
