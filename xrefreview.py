"""Cross-references in a draft, as a Copy Review check (XR1 to XR3; claude/stationkeeper-cross-references-direction.md,
moved to Copy Review by his card pick of 2026-12-20 09:32 MT, "Technical Editing, a Copy Review check").

Every cross-reference in the draft is one finding in Copy Review's list, in the group "Cross-references": where it is
(the section and the sentence around it), what it points to now, what it shows now and what it will show once Word
updates it, and its state: OK, Broken (the target is gone), Shows an error, Out of date, Mismatch (the words say one kind,
the target is another) or Typed (a reference typed by hand, not linked). The app reads; Word fixes: the accepted ones go
to Stationkeeper Data\\xref_fixes.json, and Stationkeeper Macros' Apply Cross-reference Fixes re-points, links and updates
them in the open document (the draft or its edited copy), with tracked changes on.

findings(path, std=None) -> [finding]       one per reference (fine ones too, level "OK")
targets(path, std=None) -> [target]         the draft's headings and captions, for Choose target
closest(targets, finding) -> [target]       best first: same kind, same number, like words, then document order
choose(finding, target) -> finding          the finding pointed at the target the person chose
fix_of(finding) -> dict or None             what Word is to do for an accepted finding
write_fixes(folder, draft, copy, findings) -> path
Rules only (No AI); reads the .docx, changes nothing; nothing leaves the PC."""
import datetime, difflib, json, os, re

from prodengine.engine.pkg import Package, NS
from prodengine.engine.ordered import q
from prodengine.pe import docmap as D

GROUP = "Cross-references"
FIX, CHECK, OK = "Fix", "Check", "OK"
FILE = "xref_fixes.json"
FORMAT = 1
# state -> (rule id, level, what the row says)
STATES = {"Broken": ("xref_broken", FIX, "A cross-reference whose target is gone"),
          "Shows an error": ("xref_error", FIX, "A cross-reference that shows an error"),
          "Out of date": ("xref_stale", FIX, "A cross-reference that shows an old number"),
          "Mismatch": ("xref_mismatch", CHECK, "A cross-reference whose words name another kind than its target"),
          "Typed": ("xref_typed", CHECK, "A reference typed by hand, not linked"),
          "OK": ("xref_ok", OK, "A cross-reference that is fine")}
RULES = [(r, l, t) for r, l, t in STATES.values() if l != OK]     # what Copy Review lists (and the style sheet can turn off)
KINDS = ("Figure", "Table", "Exhibit", "Section")
_WORD_KIND = re.compile(r"\b(Figures?|Tables?|Exhibits?|Sections?|Volumes?|Appendix|Appendices|Attachments?)\b", re.I)
_TYPED = re.compile(r"\b(Figure|Table|Exhibit|Section)\s+(\d+(?:[.\-\u2010-\u2013]\d+)*)(?![\w.\-\u2010-\u2013]*\w)")
_ERR_TEXT = re.compile(r"Error!\s+(?:Reference source not found|Bookmark not defined)\.?", re.I)
_NUM_HEAD = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+")


def _norm_num(n):
    return re.sub(r"[\u2010-\u2013]", "-", str(n or "")).strip(".")


def _kind_word(w):
    w = (w or "").lower()
    for k in KINDS:
        if w.startswith(k.lower()):
            return k
    return {"volume": "Volume", "volumes": "Volume", "appendix": "Appendix", "appendices": "Appendix"}.get(w, w.capitalize())


# ------------------------------------------------------------------ reading
def _para_fields(p):
    """The paragraph's text ("".join of its w:t, as Copy Review reads it) and its top-level fields:
    [(start, end, instr)] where start..end is the field's shown result in that text."""
    text, out, stack = [], [], []
    pos = 0
    simple_end = []                                   # end markers of fldSimple results being read
    for el in p.iter():
        tag = el.tag
        if tag == q("fldSimple"):
            n = sum(len(t.text or "") for t in el.iter(q("t")))
            if not stack:
                out.append((pos, pos + n, " ".join((el.get(q("instr")) or "").split())))
            continue
        if tag == q("fldChar"):
            t = el.get(q("fldCharType"))
            if t == "begin":
                stack.append({"instr": "", "sep": False, "start": pos})
            elif t == "separate" and stack:
                stack[-1]["sep"] = True
                stack[-1]["start"] = pos
            elif t == "end" and stack:
                f = stack.pop()
                if not stack:
                    out.append((f["start"], pos, " ".join(f["instr"].split())))
            continue
        if tag == q("instrText") and stack and not stack[-1]["sep"]:
            stack[-1]["instr"] += el.text or ""
            if len(stack) == 1:
                continue
        if tag == q("t"):
            s = el.text or ""
            text.append(s)
            pos += len(s)
    return "".join(text), out


def _sentence(text, a, b):
    """The sentence holding text[a:b] (a sentence ends at . ! ? before a space and a capital)."""
    s = 0
    for m in re.finditer(r"(?<=[.!?])[\"'\u201d\u2019)]?\s+(?=[A-Z0-9\"\u201c(])", text):
        if m.end() <= a:
            s = m.end()
        elif m.start() >= b:
            return text[s:m.start()].strip()
    return text[s:].strip()


def _std(std):
    """The standard the draft's captions are read by (its labels); Exhibit added when the standard has no such label."""
    if not std:
        from prodengine.pe import rules as R
        std = R.resolve(R.COMPANY)
    caps = list(std.get("captions") or [])
    have = {(c["label"], c["part"]) for c in caps}
    for c in list(caps):
        if c["label"] == "Figure" and ("Exhibit", c["part"]) not in have:
            caps.append(dict(c, label="Exhibit", identifier="Exhibit" if c["part"] == "body" else "ExhibitApp"))
    return dict(std, captions=caps)


def _read(path, std=None):
    pkg = Package(path)
    dm = D.build(pkg, _std(std))
    body = pkg.tree(pkg.main).find("w:body", NS)
    pels = list(body.iter(q("p")))
    return dm, pels


def _heading_numbers(dm):
    """{para: "2.1"}: a heading's number, from its own text ("2.1 Approach") or counted by level (1 to 6, before the
    appendix), the way numbered heading styles count."""
    out, count = {}, [0] * 7
    for h in dm.headings:
        if not 1 <= h.level <= 6 or (dm.first_appendix >= 0 and h.i >= dm.first_appendix):
            continue
        count[h.level] += 1
        for k in range(h.level + 1, 7):
            count[k] = 0
        m = _NUM_HEAD.match(h.text)
        out[h.i] = m.group(1) if m else ".".join(str(count[k] or 1) for k in range(1, h.level + 1))
    return out


def _bookmark_at(dm, para):
    names = sorted(b.name for b in dm.bookmarks.values() if b.start_para == para and b.end_para == para
                   and b.name.startswith("_Ref"))
    return names[0] if names else ""


def _targets(dm):
    nums = _heading_numbers(dm)
    out = []
    for c in dm.captions:
        p = dm.paras[c.para]
        out.append({"kind": "caption", "label": c.label, "number": _norm_num(c.shown), "expected": _norm_num(c.expected),
                    "sep": c.sep,
                    "text": p.text, "para": c.para, "bookmark": _bookmark_at(dm, c.para)})
    for h in dm.headings:
        out.append({"kind": "heading", "label": "Section", "number": nums.get(h.i, ""), "expected": nums.get(h.i, ""),
                    "text": h.text, "para": h.i, "level": h.level, "bookmark": _bookmark_at(dm, h.i)})
    return sorted(out, key=lambda t: t["para"])


def targets(path, std=None):
    dm, _p = _read(path, std)
    return _targets(dm)


def _section_of(dm):
    out, cur = {}, ""
    heads = {h.i: h.text for h in dm.headings}
    for p in dm.paras:
        if p.i in heads and heads[p.i]:
            cur = heads[p.i]
        out[p.i] = cur
    return out


def _as(field, kind):
    """How the reference shows its target: label_number, number, text or page."""
    parts = field.split()
    if parts and parts[0].upper() == "PAGEREF":
        return "page"
    sw = {s.lower() for s in parts[2:]}
    if sw & {"\\r", "\\n", "\\w"}:
        return "number"
    return "label_number" if kind == "caption" else "text"


def _shows_as(t, how):
    if how == "page":
        return "(its page number)"
    if t["kind"] == "caption":                       # the caption's number as it reads now: what Word copies into the reference
        return t["number"] if how == "number" else (f"{t['label']} {t['number']}" if how == "label_number" else t["text"])
    return (t["number"] or t["text"]) if how == "number" else t["text"]


def _words_kind(text, a, shown):
    """The kind the words name, in the result itself ("Figure 3") or just before it ("see Table [3]")."""
    m = _WORD_KIND.search(shown or "")
    if m:
        return _kind_word(m.group(1))
    before = text[max(0, a - 14):a]
    ms = list(_WORD_KIND.finditer(before))
    if ms and not before[ms[-1].end():].strip():
        return _kind_word(ms[-1].group(1))
    return ""


def _mismatch(word, t):
    if not word or t is None:
        return False
    if t["kind"] == "caption":
        return word in KINDS and word != t["label"] and not (word == "Exhibit" or t["label"] == "Exhibit")
    return word in ("Figure", "Table", "Exhibit")


def _stale(t, how, shown):
    """True when the reference shows an old number (a caption renumbered since) or an old heading's words."""
    if how == "page" or not shown:
        return False
    if t["kind"] == "caption":
        m = list(re.finditer(r"(?:\b[A-Z][.\-\u2010-\u2013]?)?\d+(?:[.\-\u2010-\u2013]\d+)*", shown))
        return bool(m) and _norm_num(m[-1].group(0)) != t["number"]
    if how == "text":
        return " ".join(shown.split()).casefold() != " ".join(t["text"].split()).casefold()
    return False


def _finding(state, para, a, b, text, section, hit, fix, why, x):
    rid, level, title = STATES[state]
    return {"key": f"{rid}|{para}|{a}|{hit}", "rule": rid, "title": title, "group": GROUP, "level": level, "para": para,
            "start": a, "end": b, "hit": hit, "fix": fix, "sentence": _sentence(text, a, b), "section": section,
            "why": why, "xref": x}


def findings(path, std=None):
    """One finding per cross-reference in the body (text boxes in it too; headers, footers and notes are not read)."""
    dm, pels = _read(path, std)
    tg = _targets(dm)
    by_para = {t["para"]: t for t in tg}
    caps = {c.para for c in dm.captions}
    heads = {h.i for h in dm.headings}
    sec = _section_of(dm)
    out = []
    per = {}
    for i, el in enumerate(pels):
        per[i] = _para_fields(el)
    used = set()
    for x in dm.xrefs:
        text, fields = per.get(x.para, ("", []))
        slot = next((k for k, (a, b, ins) in enumerate(fields) if (x.para, k) not in used and len(ins.split()) > 1
                     and x.target in ins.replace('"', " ").split()), None)
        a, b = (fields[slot][0], fields[slot][1]) if slot is not None else (0, 0)
        if slot is not None:
            used.add((x.para, slot))
        instr = fields[slot][2] if slot is not None else f"{x.kind} {x.target}"
        bm = dm.bookmarks.get(x.target)
        t = by_para.get(bm.start_para) if bm is not None else None
        how = _as(instr, t["kind"] if t else "caption")
        shown = x.shown
        word = _words_kind(text, a, shown)
        info = {"field": instr, "kind": x.kind, "old": x.target, "shows": shown, "points": "", "will": shown, "as": how,
                "words": word, "target": t, "do": ""}
        if x.status == "broken":
            state = "Broken"
            info.update(points="(the target was deleted)", will="Error! Reference source not found.", target=None, do="relink")
            fix, why = "Choose the target, then Accept", (f"It points to {x.target}, which is no longer in the draft. "
                                                         "Choose what it should point to; Word re-points it.")
        else:
            info["points"] = t["text"] if t else (x.target_now or x.target)
            info["will"] = _shows_as(t, how) if t else shown
            if _mismatch(word, t):
                state, info["do"] = "Mismatch", "relink"
                fix = "Choose the right target, or Skip here"
                why = (f"The words say {word}; it points to {info['points'][:60]}. Updating will not fix that. "
                       "Choose the target it should point to.")
            elif x.status == "error_shown" or shown.startswith("Error!"):
                state, info["do"] = "Shows an error", "update"
                fix, why = f"Update in Word: {info['will']}", "The target is there; Word shows an error until the field is updated."
            elif t and _stale(t, how, shown):
                state, info["do"] = "Out of date", "update"
                fix, why = f"Update in Word: {info['will']}", (f"It shows {shown}; the target now reads {info['will']}. "
                                                              "Word updates it.")
            else:
                state, fix, why = "OK", "", "Points where it should."
        out.append(_finding(state, x.para, a, b, text, sec.get(x.para, ""), shown, fix, why, info))
    # typed references (not inside a field), in running text
    nums = {}
    for t in tg:
        nums.setdefault((t["label"], t["number"]), []).append(t)
    for i, el in enumerate(pels):
        if i in caps or i in heads:
            continue
        p = dm.paras[i] if i < len(dm.paras) else None
        if p is not None and (p.style.lower().startswith("toc") or p.style.lower() == "table of figures"):
            continue
        text, fields = per[i]
        for m in _ERR_TEXT.finditer(text):            # a reference Word turned into plain text, error and all
            a, b = m.start(), m.end()
            if any(fa < b and a < fb for fa, fb, _i in fields):
                continue
            info = {"field": "", "kind": "", "old": "", "shows": m.group(0), "points": "(no target: the reference is plain text)",
                    "will": m.group(0), "as": "", "words": _words_kind(text, a, ""), "target": None, "do": "link",
                    "typed": m.group(0)}
            out.append(_finding("Broken", i, a, b, text, sec.get(i, ""), m.group(0), "Choose the target, then Accept",
                                "A cross-reference that was turned into plain text with its error. Choose what it should "
                                "point to; Word puts a cross-reference in its place.", info))
        for m in _TYPED.finditer(text):
            a, b = m.start(), m.end()
            if any(fa < b and a < fb for fa, fb, _i in fields):
                continue
            word, num = m.group(1).capitalize(), _norm_num(m.group(2))
            if word == "Section" and "." not in num and "-" not in num and not any(t["number"] == num for t in tg
                                                                                   if t["kind"] == "heading"):
                continue                                              # "section 3" of a law, a contract: not ours
            hits = nums.get((word, num), [])
            t = hits[0] if len(hits) == 1 else None
            info = {"field": "", "kind": "", "old": "", "shows": m.group(0), "points": t["text"] if t else "(no target found)",
                    "will": m.group(0), "as": "label_number" if word != "Section" else "number", "words": word,
                    "target": t, "do": "link", "typed": m.group(0) if word != "Section" else m.group(2)}
            fix = (f"Link to {t['text'][:60]}" if t else "Choose the target to link")
            why = ("Typed by hand, so it will not follow if the numbers change. Accept: Word links it with a cross-reference."
                   if t else f"Typed by hand, and no {word.lower()} {num} was found in the draft. Choose the target to link.")
            out.append(_finding("Typed", i, a, b, text, sec.get(i, ""), m.group(0), fix, why, info))
    return sorted(out, key=lambda f: (f["para"], f["start"]))


# ------------------------------------------------------------------ choosing a target
def closest(tg, f):
    """The draft's targets, best first for this finding."""
    x = f.get("xref") or {}
    word = x.get("words") or ""
    num = ""
    m = re.search(r"(\d+(?:[.\-\u2010-\u2013]\d+)*)", x.get("shows") or "")
    if m:
        num = _norm_num(m.group(1))
    near = x.get("points") or x.get("shows") or ""

    def score(t):
        same_kind = (t["label"] == word) if word else t["kind"] == "caption"
        same_num = bool(num) and num in (t["number"], t["expected"])
        like = difflib.SequenceMatcher(None, near.lower(), t["text"].lower()).ratio()
        return (-int(same_kind), -int(same_num), -round(like, 2), t["para"])
    return sorted(tg, key=score)


def choose(f, t):
    """The finding, pointed at target t (Choose target...)."""
    x = dict(f.get("xref") or {})
    x["target"] = dict(t)
    x["points"] = t["text"]
    if not x.get("as"):
        x["as"] = "label_number" if t["kind"] == "caption" else "text"
    if x.get("do") != "link":
        x["do"] = "relink"
    x["will"] = _shows_as(t, x["as"])
    f = dict(f, xref=x)
    f["fix"] = f"Point to {t['text'][:60]}" if x["do"] == "relink" else f"Link to {t['text'][:60]}"
    return f


def fix_of(f):
    """What Word is to do for an accepted finding, or None when there is nothing to do (no target chosen)."""
    x = f.get("xref") or {}
    do, t = x.get("do"), x.get("target")
    if do not in ("update", "relink", "link") or (do in ("relink", "link") and not t):
        return None
    return {"key": f["key"], "do": do, "para": f["para"] + 1, "context": f["sentence"][:250], "shown": x.get("shows", ""),
            "old": x.get("old", ""), "typed": x.get("typed", ""), "as": x.get("as", ""),
            "target": {k: t.get(k, "") for k in ("kind", "label", "number", "text", "bookmark")} if t else None}


def write_fixes(folder, draft, copy, fs):
    """The accepted cross-reference fixes for Word, by draft. Other drafts' entries are kept. folder: the effort's
    Stationkeeper Data folder (or one beside the draft with no effort). Returns the path."""
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, FILE)
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            data = {}
    except (OSError, ValueError):
        data = {}
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = [r for r in (fix_of(f) for f in fs) if r]
    data.setdefault("drafts", {})[os.path.basename(draft)] = {"checked": now, "copy": os.path.basename(copy or ""),
                                                             "fixes": rows}
    data["format"], data["written"] = FORMAT, now
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return p
