"""Choices made on purpose (4.315.0, BD-E; claude/stationkeeper-where-things-stand-direction.md; his words 2026-12-22 16:05 MT, "some of
what we had as first use and some not were deliberate choices we made and the person reworking some author content didn't
know that", and his pick 16:08 MT, "Warn before, catch after").

A choice is how one term is written in one sentence of a volume: spelled out with the acronym, the acronym alone, or the
words alone. It is kept with the term and the sentence, so a reworked sentence does not lose it: in a later draft its
place is the same sentence, else the closest one that has the term or its words; when that sentence was cut, the volume's
first use answers for a choice that was about the first use, and any other is said as gone. Nothing is guessed.

Before: with_comments writes a copy with a Word comment on each choice (setupcomments; Submission Check and take_out know
them). After: check says which were undone, and put_back is the finding acrfix.fix writes as a tracked change in a copy.
The draft itself is only read. Rules only (No AI); nothing leaves the PC.

mark(ws, volume, path, term, meaning, para, start, end, reason, who) -> the choice; unmark and let_go(ws, volume, choice); choices(ws, volume)
check(choices, path) -> [{"choice", "state": KEPT | UNDONE | GONE, "para", "start", "end", "was", "now", "text"}]
with_comments(path, out, choices) -> how many; take_out(path) -> how many
write_shared(effort_path, ws, volume, path) -> the macros' file, on_purpose.json"""
import datetime, difflib, json, os, re, shutil, zipfile

import acrfix as F

KEY = "on_purpose"                                       # workspace: {volume: [choice]}
FILE, FORMAT = "on_purpose.json", 1
BOTH, TERM, WORDS = "both", "term", "words"
KEPT, UNDONE, GONE = "kept", "undone", "gone"
SAYS = {BOTH: "is spelled out here", TERM: "is left as the acronym here", WORDS: "is written in words here, without the acronym"}
CLOSE = 0.55                                             # how alike a reworked sentence is to the one kept, at least
_END = re.compile(r"(?<=[.!?])[\"'\u201d)]*\s+(?=[\"'\u201c(]?[A-Z0-9])")


# ------------------------------------------------------------------ kept with the effort
def _all(ws):
    got = ws.get(KEY, {}) if ws is not None else {}
    return {v: [c for c in rows if isinstance(c, dict) and c.get("term") and c.get("sentence")]
            for v, rows in (got.items() if isinstance(got, dict) else ()) if isinstance(rows, list)}


def choices(ws, volume):
    """The volume's choices; one let go is left out."""
    return [c for c in _all(ws).get(volume or "", []) if not c.get("let_go")]


def _same(a, b):
    return a["term"] == b["term"] and a["sentence"] == b["sentence"] and a.get("nth", 0) == b.get("nth", 0)


def mark(ws, volume, path, term, meaning, para, start, end, reason="", who=""):
    """The choice at one place of a draft; one already kept there is replaced. None when the term is not there."""
    texts, body = _read(path)
    at = next((o for o in _places(texts, term, meaning) if o["para"] == para and o["start"] < end and start < o["end"]), None)
    if at is None:
        return None
    first = next((o for o in _places(body, term, meaning)), None)
    c = {"term": term, "meaning": meaning or "", "how": at["how"], "written": at["text"], "sentence": at["sentence"], "nth": at["nth"],
         "first": bool(first) and (first["para"], first["start"]) == (at["para"], at["start"]),
         "reason": " ".join((reason or "").split()), "who": (who or "").strip(),
         "at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "draft": os.path.basename(path)}
    allv = _all(ws)
    allv[volume or ""] = [x for x in allv.get(volume or "", []) if not _same(x, c)] + [c]
    ws.set(KEY, allv)
    return c


def unmark(ws, volume, choice):
    allv = _all(ws)
    allv[volume or ""] = [x for x in allv.get(volume or "", []) if not _same(x, choice)]
    ws.set(KEY, allv)


def let_go(ws, volume, choice, on=True):
    """Not on purpose anymore (on), or kept again as it was (Undo)."""
    allv = _all(ws)
    allv[volume or ""] = [{**{k: v for k, v in x.items() if k != "let_go"}, **({"let_go": True} if on else {})} if _same(x, choice) else x
                          for x in allv.get(volume or "", [])]
    ws.set(KEY, allv)


# ------------------------------------------------------------------ reading a draft
def _read(path):
    """(every paragraph's text but the volume's own acronym list and pictures; the same, the body text only)."""
    import firstusestart as FS
    from lxml import etree
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml")); styles = FS.styles(z)
    paras = F._paras(root)
    _rows, listed, _forms = F._acr_table(root)
    kinds = FS.layout(paras, styles)
    texts = ["" if p in listed or F._in_figure(p) or kinds[i] == "toc" else F._text(p) for i, p in enumerate(paras)]
    return texts, ["" if kinds[i] or F._in_table(p) else tx for i, (p, tx) in enumerate(zip(paras, texts))]


def _not_ends():
    """4.378.0 (D42 i): a full stop that ends no sentence ("the U.S. Navy")."""
    import compliance
    return compliance._ABBR


def _inside(a, b):
    """Every word of a, side by side in b: a sentence kept before 4.378.0 may be the part of one that was cut at "U.S."."""
    return len(a) > 3 and any(b[k:k + len(a)] == a for k in range(len(b) - len(a) + 1))


def _places(texts, term, meaning):
    """Each place the term is written, in order: how, and the sentence it is in (nth: which one of that sentence)."""
    words = [w for w in (F._loose(m) for m in F.meanings(meaning)) if w] if (meaning or "").strip() else []
    kinds = [(TERM, F._term_rx(term))]
    if words:
        kinds = [(BOTH, F._spelled_rx(term, meaning)), *kinds, (WORDS, re.compile(r"(?<!\w)(?:" + "|".join(words) + r")(?!\w)", re.I))]
    out = []
    for i, tx in enumerate(texts):
        if not tx:
            continue
        got = []
        for how, rx in kinds:
            for m in rx.finditer(tx):
                if not any(m.start() < e and s < m.end() for s, e, _h in got):
                    got.append((m.start(), m.end(), how))
        cuts = [0] + [m.end() for m in _END.finditer(tx) if not tx[:m.start()].endswith(_not_ends())] + [len(tx)]
        count = {}
        for s, e, how in sorted(got):
            k = max(j for j, c in enumerate(cuts[:-1]) if c <= s)
            nth = count[k] = count.get(k, -1) + 1
            out.append({"para": i, "start": s, "end": e, "how": how, "text": tx[s:e], "nth": nth, "sentence": F.show(tx[cuts[k]:cuts[k + 1]]).strip()})
    return out


def places(path, term, meaning):
    """Each place of a term in a draft, to choose from: [{"para", "start", "end", "how", "text", "sentence", "first"}]."""
    texts, body = _read(path)
    first = next(iter(_places(body, term, meaning)), None)
    return [dict(o, first=bool(first) and (o["para"], o["start"]) == (first["para"], first["start"])) for o in _places(texts, term, meaning)]


def _bare(sentence, term, meaning):
    """The sentence without how the term is written in it, for comparing."""
    out, at = "", 0
    for o in _places([sentence], term, meaning):
        out += sentence[at:o["start"]] + " \u25a1 "; at = o["end"]
    return re.findall(r"\w+|\u25a1", (out + sentence[at:]).casefold())


def _find(c, texts, body):
    """The choice's place in this draft, or None."""
    here = _places(texts, c["term"], c.get("meaning", ""))
    if not here:
        return None
    mine, alike = _bare(c["sentence"], c["term"], c.get("meaning", "")), {}
    for o in here:
        if o["sentence"] not in alike:
            now = _bare(o["sentence"], c["term"], c.get("meaning", ""))
            alike[o["sentence"]] = max(difflib.SequenceMatcher(None, mine, now, autojunk=False).ratio(), CLOSE if _inside(mine, now) else 0)
    best = max(alike.values())
    if best >= CLOSE:
        at = [o for o in here if alike[o["sentence"]] == best]
        at = [o for o in at if o["nth"] == c.get("nth", 0)] or at
        return next((o for o in at if o["how"] == c["how"]), at[0])     # sentences alike: the one that has the choice
    return next(iter(_places(body, c["term"], c.get("meaning", ""))), None) if c.get("first") else None


def check(chosen, path):
    """Each choice in this draft: kept, undone (with what it was and what it is now), or gone."""
    texts, body = _read(path)
    out = []
    for c in chosen:
        o = _find(c, texts, body)
        if o is None:
            out.append({"choice": c, "state": GONE, "was": c["written"], "now": ""}); continue
        out.append({"choice": c, "state": KEPT if o["how"] == c["how"] else UNDONE, "para": o["para"], "start": o["start"], "end": o["end"],
                    "was": c["written"], "now": F.show(o["text"]), "sentence": o["sentence"], "text": texts[o["para"]]})
    return out


def put_back(r):
    """The finding acrfix.fix writes: the words as they were chosen, in place of what is there. None unless undone."""
    if r["state"] != UNDONE:
        return None
    ctx, at = F._ctx(r["text"], r["start"], r["end"])
    return {"term": r["choice"]["term"], "definition": r["choice"].get("meaning", ""), "kind": KEY, "changed": True, "para": r["para"] + 1,
            "edits": [{"para": r["para"] + 1, "context": ctx, "at": at, "find": r["text"][r["start"]:r["end"]], "replace": r["was"]}]}


# ------------------------------------------------------------------ before: shown to the person editing
def words(c):
    """The comment on a choice."""
    day = ""
    try:
        d = datetime.datetime.fromisoformat(c.get("at", "")); day = f"{d:%b} {d.day}"
    except ValueError:
        pass
    by = ", ".join(x for x in (c.get("who", ""), day) if x)
    why = c.get("reason", "")
    return (f"On purpose: {c['term']} {SAYS[c['how']]}." + (f" {why}{'' if why[-1:] in '.!?' else '.'}" if why else "") +
            " Please keep it this way." + (f" ({by})" if by else ""))


def with_comments(path, out, chosen):
    """A copy of the draft with a comment on each choice it still has. Stationkeeper's own from before are taken out first."""
    import setupcomments as SC
    shutil.copyfile(path, out)
    take_out(out)
    at = {}
    for r in check(chosen, out):
        if r["state"] == KEPT:
            at.setdefault(r["para"], []).append(words(r["choice"]))
    return SC.add_at(out, at)


def take_out(path):
    """Stationkeeper's comments out of a file; a person's stay. Returns how many."""
    import setupcomments as SC
    return SC.strip(path)


# ------------------------------------------------------------------ the macros' file
def shared_path(effort_path):
    import effortdata as ED
    return os.path.join(ED.folder(effort_path), FILE)


def _volume(checked, path, now):
    """One volume's entry in on_purpose.json, from what check says of its draft."""
    rows = []
    for r in checked:
        if r["state"] == KEPT:
            ctx, at = F._ctx(r["text"], r["start"], r["end"])
            rows.append({"term": r["choice"]["term"], "para": r["para"] + 1, "context": ctx, "at": at,
                         "find": r["text"][r["start"]:r["end"]], "comment": words(r["choice"])})
    return {"draft": os.path.basename(path), "checked": now, "choices": rows, "undone": sum(r["state"] == UNDONE for r in checked)}


def _others(ws, volume, now):
    """The entries of the effort's other volumes with choices, each from its newest draft."""
    import diag
    import draftvols as DV
    out, have = {}, {v for v, rows in _all(ws).items() if v != (volume or "") and any(not c.get("let_go") for c in rows)}
    try:
        all_drafts = DV.drafts(ws, None) if have else []
    except Exception:  # noqa: BLE001
        diag.swallowed(); all_drafts = []
    for d in all_drafts:
        try:
            if d["volume"] in have and d.get("file"):
                out[d["volume"]] = _volume(check(choices(ws, d["volume"]), d["file"]), d["file"], now)
        except Exception:  # noqa: BLE001  a draft that cannot be read: its volume comes back at its next check
            diag.swallowed()
    return out


def write_shared(effort_path, ws, volume, path, undone=0):
    """on_purpose.json: for each volume, the choices its draft still has, where Word finds them, and their comments;
    undone: how many choices this draft undid are still to answer (the Overview board counts them)."""
    if not effort_path:
        return ""
    import effortdata as ED
    p = shared_path(effort_path)
    whole = os.path.exists(p)
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("volumes"), dict):
            data, whole = {}, False
        if int(data.get("format") or FORMAT) > FORMAT:   # a newer app's file is kept as it is
            return p
    except (OSError, ValueError, TypeError):
        data, whole = {}, not whole
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    data = {"format": FORMAT, "written": now, "volumes": dict(data.get("volumes") or {})}
    if not whole:                                          # 4.378.0 (D42 g): it could not be read: the other volumes come from the effort
        data["volumes"].update(_others(ws, volume, now))
    data["volumes"][volume or ""] = dict(_volume(check(choices(ws, volume), path), path, now), undone=int(undone))
    ED._write(p, json.dumps(data, ensure_ascii=False, indent=1).encode("utf-8"))
    return p
