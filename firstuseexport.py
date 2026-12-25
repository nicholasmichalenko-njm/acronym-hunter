"""First use (Excel) (4.196.0, FU3; claude/stationkeeper-acronyms-direction.md, "First use: front matter, headings, an
export, and one set of answers", design 7; his answer FUD4 of 2026-12-14 20:54 MT, "One workbook, two tabs").

One workbook from Export the list...: tab Acronyms, one row per acronym per volume in reading order (Term, Meaning,
Volume, Section, Page, Sentence, Status); tab Units and symbols, the units and symbols found (never held to first use:
Term, Type, Meaning, Volume, Uses, First found, Sentence). Each volume's newest draft is read as First use reads it
(acrfix.check, from the volume's start). Values only: nothing in the file is a live link; it is read once when written.

build(volumes, entries, types, answers_of) -> (acronym rows, unit rows)
    volumes [(volume, draft path, start words or None)]; entries [(term, meaning)]; types {term: Acronym|Unit|Symbol|...};
    answers_of(volume) -> {finding key: "fix" | "leave"} (firstusefix.answers)
write(path, acronym rows, unit rows) -> (n acronyms, n units)
Rules only (No AI); nothing leaves the PC; the drafts are only read."""
import re

ACR_COLS = ("Term", "Meaning", "Volume", "Section", "Page", "Sentence", "Status")
UNIT_COLS = ("Term", "Type", "Meaning", "Volume", "Uses", "First found", "Sentence")
UNIT_TYPES = ("Unit", "Symbol")
STATUS = {"before": "Used before it is spelled out", "again": "Spelled out again", "once": "Used once",
          "differs": "Spelled out differently", "few": "Below the first-use number"}   # FT-A   # UO-A: spelled out or not
SPELLED, OUTSIDE = "Spelled out at first use", "Used only outside the text"
ANSWER = {"fix": "Accepted", "leave": "Denied", "fixed": "Fixed in Word"}   # 4.197.0 (FU4): fixed on the Word form; 4.250.0 (AM5, C41)
MISSING = "Missing first use"          # 4.250.0 (AM5, C43): used, never spelled out in the volume
ONCE = {"fix": "written out", "fixed": "written out", "leave": "acronym kept"}   # 4.211.1 (UO-B, design 8)


def once_status(answer):
    """4.211.1 (UO-B): Used once with its answer: written out, acronym kept, or waiting."""
    return f"Used once: {ONCE.get(answer or '', 'waiting')}"


_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def sentence(text, term):
    """The sentence of a paragraph that holds the term (the whole paragraph when it is one sentence)."""
    import acrfix as F
    text = " ".join(str(text or "").split())
    rx = F._term_rx(term)
    for s in _END.split(text):
        if rx.search(s):
            return s.strip()
    return text[:300]


def _at(lines, para, term):
    """Reading order: the paragraph, then the place in it."""
    import acrfix as F
    m = F._term_rx(term).search(lines[para - 1]) if 0 < para <= len(lines) else None
    return (para, m.start() if m else 0)


def _type(types, term):
    return str((types or {}).get(term, "") or "").replace(" (Candidate)", "") or "Acronym"


def build(volumes, entries, types, answers_of=None):
    import acrfix as F
    import firstusefix as FX
    meaning = {t: (d or "") for t, d in entries if t}
    acronyms = {t for t in meaning if _type(types, t) == "Acronym"}
    acr, units = [], []
    for volume, path, start, *more in volumes:          # FT-A: (volume, path, start, need)
        if not path:
            continue
        rep = F.check(path, __import__("acrdoubt").entries_for(entries, path, volume), None, acronyms, start, need=more[0] if more else None)
        lines = F.draft_text(path).split("\n")
        got = answers_of(volume) if answers_of else {}
        per = {}
        for f in rep["findings"]:
            if f["kind"] in STATUS:
                per.setdefault(f["term"], []).append(f)
        mine = []
        for term, n in rep["use"].items():
            first = (rep.get("first_at") or {}).get(term) or {}
            para = first.get("para", 0)
            words = sentence(lines[para - 1], term) if 0 < para <= len(lines) and first.get("text") else ""
            kind = _type(types, term)
            if kind in UNIT_TYPES:
                where = first.get("head", "") + (f", page {first['page']}" if first.get("page") else "")
                units.append({"Term": term, "Type": kind, "Meaning": meaning.get(term, ""), "Volume": volume, "Uses": n,
                              "First found": where.strip(", "),
                              "Sentence": sentence(lines[para - 1], term) if 0 < para <= len(lines) else "", "_at": _at(lines, para, term)})
                continue
            if term not in acronyms:
                continue                     # an abbreviation is not held to first use
            fs = per.get(term, [])
            if not first.get("text"):
                status = [OUTSIDE]
            else:
                status = [(MISSING if k == "before" and not any(f.get("spelled") for f in fs if f["kind"] == k) else STATUS[k])
                          for k in ("before", "again", "differs", "few") if any(f["kind"] == k for f in fs)] or (
                    [] if any(f["kind"] == "once" for f in fs) else
                    ["On the list, no first use"] if term in (rep.get("no_first_use") or {}) else [SPELLED])   # FT-A
            status += [once_status(got.get(FX.key(f))) for f in fs if f["kind"] == "once"]      # 4.211.1 (UO-B): its answer in it
            status += list(dict.fromkeys(ANSWER[got[FX.key(f)]] for f in fs if got.get(FX.key(f)) in ANSWER and f["kind"] != "once"))
            f0 = next((f for f in fs if f["kind"] == "before"), None)
            if f0 is not None:               # the first use in the text is the finding's own place
                words = sentence(lines[f0["first"][0]], term) if f0["first"][0] < len(lines) else words
            mine.append({"Term": term, "Meaning": meaning.get(term, ""), "Volume": volume,
                         "Section": first.get("head", "") if first.get("text") else "",
                         "Page": first.get("page", "") if first.get("text") else "", "Sentence": words,
                         "Status": "; ".join(status), "_at": _at(lines, para, term) if first.get("text") else (10 ** 9, 0)})
        acr += sorted(mine, key=lambda r: (r["_at"], r["Term"].casefold()))
    units.sort(key=lambda r: (r["Volume"], r["_at"], r["Term"].casefold()))
    order = {v[0]: i for i, v in enumerate(volumes)}
    units.sort(key=lambda r: order.get(r["Volume"], 0))
    return acr, units


def write(path, acr, units):
    import openpyxl
    from openpyxl.styles import Font
    wb = openpyxl.Workbook()
    for sh, cols, rows, widths in ((wb.active, ACR_COLS, acr, (14, 34, 20, 30, 8, 70, 40)),
                                   (wb.create_sheet(), UNIT_COLS, units, (12, 10, 30, 20, 8, 34, 70))):
        sh.title = "Acronyms" if cols is ACR_COLS else "Units and symbols"
        sh.append(list(cols))
        for c in sh[1]:
            c.font = Font(bold=True)
        for r in rows:
            sh.append([_plain(r.get(c, "")) for c in cols])
        for col, wd in zip("ABCDEFG", widths):
            sh.column_dimensions[col].width = wd
        sh.freeze_panes = "A2"
    wb.save(path)
    return len(acr), len(units)


def _plain(v):
    """A value as text Excel never reads as a formula."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@"):
        return "'" + v
    return v
