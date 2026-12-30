"""4.270.0 (RC-C of claude/stationkeeper-rules-direction.md, open item 215, his card RC4 of 2026-12-20 20:07 MT "Must holds
Submit, Should flags"): which Submission Check lines belong to which rule, and whether a failed line holds Submit.

A line fails a Must rule that is in force and on for the effort: it holds Submit until it is fixed, or until the rule is
set for the effort (turned off there, with RF1's confirm). A Should line is flagged and Submit goes ahead. Lines that no
rule keeps (the matrix, structure, acronyms) hold nothing: they were never rules. Claude's call 4 on that page: the hold
is read by Submission Check and by Mark submitted (After Submission); Copy Review shows the strength but holds nothing.

mark(config_dir, ws, reports) sets each line's "rules", "strength" and "holds"; held(reports) gives the lines that hold
Submit; say(n) is the line the page shows. The CUI banner and file properties checks (Claude's call 2) are here too."""
import re

import ruleguard as RG

# (section, check) -> the rules the line keeps
LINE_RULES = {
    ("Page limits", "Pages against the limit"): ("S-pages",),
    ("Page limits", "Pages ticked out found"): ("S-left_out",),
    ("Format rules", "Against the standards"): ("R9", "L-body_font", "L-body_size"),
    ("Format rules", "Page size"): ("S-page_size",),
    ("PDF against Word", "The same words, in order"): ("S-pdf_word",),               # 4.361.0 (PW-1)
    ("PDF against Word", "The same pages, in order"): ("S-pdf_word",),
    ("PDF against Word", "Comments left in the PDF"): ("S-pdf_comments",),
    ("PDF against Word", "Blank pages"): ("S-pdf_marks",),
    ("PDF against Word", "Bookmarks"): ("S-pdf_marks",),
    ("PDF against Word", "Contents page numbers"): ("S-pdf_marks",),
    ("Leftovers", "Setup text, hidden text, comments, tracked changes, placeholders"): ("placeholders", "file_left"),
    ("Leftovers", "File properties"): ("S-meta",),
    ("Markings", "Proprietary legend on the cover"): ("R3",),
    ("Markings", "Page marking on every page"): ("R3", "L-marking"),
    ("Markings", "CUI banner on every page"): ("C-cui_banner",),
    ("Files", "The PDF as the portal takes it"): ("S-text",),
    ("Files", "The package folder"): ("S-all",),
    ("Files", "The Word file can be read"): ("placeholders", "file_left"),            # 4.375.0 (E41): they were not checked
}
PROPS = "File properties"
CUI_CHECK = "CUI banner on every page"


def problem_rule(p):
    """One of the PDF's problems (pkgcheck) by the rule it breaks."""
    p = p.lower()
    if " mb" in p and "limit" in p:
        return "S-file_size"
    if "file name" in p:
        return "S-file_name"
    if "page size" in p:
        return "S-page_size"
    if "page limit" in p:
        return "S-pages"
    return "S-text"


def rules_of(line):
    rids = LINE_RULES.get((line.get("section"), line.get("check")), ())
    if line.get("check") == "The PDF as the portal takes it" and line.get("status") == "Fail":
        got = [problem_rule(p) for p in (line.get("detail") or "").split("; ") if p.strip()]
        rids = tuple(dict.fromkeys(got)) or rids
    return rids


def _holds(r):
    return r is not None and r.get("on", True) is not False and r.get("in_force", True) and r.get("strength") == RG.MUST


def mark(config_dir, ws, reports):
    """Each line's rules, strength (Must when any of them is a Must in force) and whether it holds Submit."""
    have = RG.by_id(RG.every(config_dir, ws, rows=[]))
    for rep in reports or ():
        for x in rep.get("lines") or ():
            rids = rules_of(x)
            x["rules"] = list(rids)
            if not rids:
                x["strength"], x["holds"] = "", False
                continue
            must = any(_holds(have.get(rid)) for rid in rids)
            x["strength"] = RG.MUST if must else RG.SHOULD
            x["holds"] = must and x.get("status") == "Fail"
    return reports


def held(reports):
    return [x for rep in reports or () for x in rep.get("lines") or () if x.get("holds")]


def held_last(ws):
    """The lines holding Submit at the last Submission Check (kept with it in the effort)."""
    try:
        return held(((ws.get("final_last") if ws is not None else None) or {}).get("reports"))
    except Exception:  # noqa: BLE001
        return []


def say(n):
    if not n:
        return ""
    return f"Submit is held: {n} Required finding{'s' if n != 1 else ''} to fix, or set the rule for the effort on Rules."


# ------------------------------------------------------------------ Claude's call 2: the two new checks
_PATH = re.compile(r"[A-Za-z]:\\|\\\\|/Users/|/home/|\\Users\\")


def docx_props(docx):
    """Author, last saved by, company and template in a Word file's properties: what would go out with it."""
    import zipfile
    out = {}
    try:
        with zipfile.ZipFile(docx) as z:
            names = set(z.namelist())
            core = z.read("docProps/core.xml").decode("utf8", "replace") if "docProps/core.xml" in names else ""
            app = z.read("docProps/app.xml").decode("utf8", "replace") if "docProps/app.xml" in names else ""
    except Exception:  # noqa: BLE001
        return out
    for tag, label, text in (("dc:creator", "Author", core), ("cp:lastModifiedBy", "Last saved by", core),
                             ("Company", "Company", app), ("Template", "Template", app), ("Manager", "Manager", app)):
        m = re.search(rf"<{tag}>([^<]*)</{tag}>", text)
        v = (m.group(1).strip() if m else "")
        if not v or (tag == "Template" and v.casefold() in ("normal.dotm", "normal.dot", "normal")):
            continue
        out[label] = v
    return out


def pdf_props(meta):
    """The PDF's author and any path in its properties."""
    out = {}
    for k, v in (meta or {}).items():
        v = str(v or "").strip()
        if not v:
            continue
        if k == "Author" or _PATH.search(v):
            out[k] = v
    return out


def props_line(docx, meta):
    """Leftovers > File properties: no author names, company paths or template names in a file's properties (S-meta)."""
    got = {}
    if docx:
        got.update({f"Word {k.lower()}": v for k, v in docx_props(docx).items()})
    if meta is not None:
        got.update({f"PDF {k.lower()}": v for k, v in pdf_props(meta).items()})
    if got:
        return ("Fail", "Clear these before it goes out (File > Info > Inspect Document in Word): "
                + "; ".join(f"{k}: {v}" for k, v in got.items()))
    return ("Pass", "No author, company, template or path in the file's properties.")


def cui_line(texts, skip=()):
    """Markings > CUI banner on every page: "CUI" at the top or bottom of every page, and the designation block on page 1."""
    miss = []
    for i, t in enumerate(texts or (), 1):
        if i in skip:
            continue
        lines = [ln.strip() for ln in (t or "").splitlines() if ln.strip()]
        ends = lines[:3] + lines[-3:]
        if not any(re.search(r"\bCUI\b", ln) for ln in ends):
            miss.append(i)
    first = (texts or [""])[0] or ""
    block = re.search(r"(?i)controlled by", first) and re.search(r"(?i)\bCUI category\b|\bcategories?\b", first)
    if miss or not block:
        bits = []
        if miss:
            bits.append("No CUI banner on page " + ", ".join(str(n) for n in miss[:12]) + (" and more" if len(miss) > 12 else ""))
        if not block:
            bits.append("no CUI designation block (Controlled by, Category) on the first page")
        return ("Fail", "; ".join(bits) + ".")
    return ("Pass", "On every page, with the designation block on the first page.")
