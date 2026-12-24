"""Suggest Meanings: a meaning proposed for each find still to decide, for him to review (4.351.0, SM-A, open item 273;
claude/stationkeeper-acronyms-direction.md, "Suggest Meanings"). His words, 2026-12-24 15:35 MT: "take a stab at defining for
the user and still allow the finds to be reviewed"; 15:40 MT: "this has to consider the possibilities from the acronyms databases and
the customer acronym lists. And it should look at the text too".

Three sources are compared: the customer's lists, the acronym databases and the text of the documents. In the text a
meaning is looked for beside the term, then a list's meaning anywhere, then words in a row whose first letters are the
term's (acrphrase, three letters or more), and in a picture's labels the same way (picmeaning, 4.351.0). The app never makes a meaning up, and nothing is added here.

  strong   one meaning, on a list or written beside the term, and nothing disagrees
  check    several meanings, a disagreement, first letters only, or words read from a picture
  none     no source has one

sweep(finds, texts, pics) -> what the documents say. finds: {term: its find}; texts: [(place, text)], each document's places together
rows(finds, swept, left_out) -> [{"term", "group", "note", "meanings": [{"definition", "sources"}]}], strong first; a source
    is {"kind", "name", "where", "said", "words", "marks"}: marks are the matching words in the sentence, said is those words
read(files, say, stop) -> ([(place, text)], [the names of files that could not be read]); files: [(a draft's volume or "", path)]
place(where) -> a place in plain words
The sentences are found again on each run, so nothing new is saved. Rules only (No AI); nothing leaves the PC. No Qt."""
import os
import re

import acrcustlist as CL
import acrfix as F
import acrpages as AG
import acrphrase as PH

LISTS = ("program", "customer", "database")
ORDER = ("program", "customer", "beside", "database", "letters", "picture", "written")      # the Decision Card's order
GROUPS = ("strong", "check", "none")
MOST = 300                                                      # letters of a sentence shown
PLACES = 3                                                      # places shown for one meaning, one a document
_END = re.compile(r"(?<!\b[A-Z])[.!?](?=[\"')\u201d]?\s+[\"'(\u201c]?[A-Z0-9])|\n")

AGREE, UNSAID, NEW = "Your lists and the text agree", "The text never spells it out", "New to your lists"
SEVERAL, DISAGREE = "Several meanings, and the text does not say which", "The sources give different meanings"
ONE, TWO = "Several meanings on your lists, and the text has the first", "Several meanings on your lists, and the text has more than one"
DRAWN, PIC_ONE = "Your lists and a picture agree", "Several meanings on your lists, and a picture has the first"
LETTERS, PICTURE = "First letters match", "Read from a picture"


def norm(m):
    return " ".join(F._stem(w) for w in F._words(m))


def _usable(m):
    m = " ".join(str(m or "").split())
    return m if m and norm(m) and not m.startswith(("[", "(")) and not m.casefold().startswith(("multiple", "rescan")) else ""


def _flat(text):
    """The text with a page's wrapped lines joined."""
    return PH._RUNS_ON.sub(" ", str(text or ""))


# ------------------------------------------------------------------ the documents
def read(files, say=None, stop=None):
    import app_gui as A
    texts, missed = [], []
    for k, (volume, path) in enumerate(files, 1):
        if stop is not None and stop():
            break
        base = os.path.basename(path)
        if say is not None:
            say(k, len(files), base)
        try:
            if not os.path.isfile(path):
                raise FileNotFoundError(base)
            chunks = A.typed_chunks(path)
        except Exception:                                       # noqa: BLE001  the other documents are still read
            __import__("diag").swallowed()
            missed.append(base)
            continue
        texts += [(placed(volume, base, lbl), text) for lbl, text in chunks]
    return texts, missed


def placed(volume, base, lbl):
    """A passage's place as its find has it: a draft's says its volume."""
    import draftvols as DV
    lbl = str(lbl)
    inner = lbl[len(base):].strip()[1:-1] if lbl.startswith(base + " (") and lbl.endswith(")") else lbl
    return f"{DV.FROM}: {volume}{DV.SEP}{inner}" if volume else lbl


def place(where):
    import acrwhere as WH
    import draftvols as DV
    where = AG.place_of(where)
    if where.startswith(DV.FROM + ": "):
        volume, _bar, inner = where[len(DV.FROM) + 2:].partition(DV.SEP)
        return ", ".join(x for x in (f"Draft of {volume}", AG.short(inner)) if x)
    return WH.line(where)


# ------------------------------------------------------------------ the words around a meaning
def _find(text, meaning, near=""):
    """Where the meaning is written in the text (beside the term when it can be), or None."""
    rx = F._loose(meaning)
    first = None
    for m in re.finditer(r"(?<!\w)(?:" + rx + r")(?!\w)", text, re.I) if rx else ():
        if not near or near in text[max(0, m.start() - len(near) - 12):m.end() + len(near) + 12]:
            return m.span()
        first = first or m.span()
    return first


def _words(part, left=False, right=False):
    """The part in single spaces, keeping one at the end it had one (left: its start, right: its end)."""
    out = " ".join(part.split())
    return (" " if left and part[:1].isspace() else "") + out + (" " if right and out and part[-1:].isspace() else "")


def sentence(text, a, b):
    """(the sentence that holds text[a:b], [where those words are in it]), cut around them when it is very long."""
    start = max((m.end() for m in _END.finditer(text, 0, a)), default=0)
    end = _END.search(text, b)
    before, mine, after = _words(text[start:a], right=True), _words(text[a:b]), _words(text[b:end.end() if end else len(text)], left=True)
    room = max(40, (MOST - len(mine)) // 2)
    if len(before) > room:
        before = "..." + before[-room:].split(" ", 1)[-1]
    if len(after) > room:
        after = after[:room].rsplit(" ", 1)[0] + "..."
    return before + mine + after.rstrip(), [(len(before), len(before) + len(mine))]


# ------------------------------------------------------------------ what the lists say
def _listed(d):
    """[(kind, its name, meaning)] from the program's other documents, the customer's lists and the databases."""
    out = [("program", x.get("why") or "Decided in another document", x.get("definition")) for x in d.get("program_meanings") or []]
    for m in d.get("client_definitions") or []:
        out.append(("customer", CL.says(CL.names(d, m)), m))
    if d.get("in_db"):
        typed = d.get("picked") if d.get("picked_new") else None
        out += [("database", "Acronym Database", m) for m in d.get("db_definitions" if d.get("client") else "definitions") or [] if m != typed]
    return [(k, n, _usable(m)) for k, n, m in out if _usable(m)]


# ------------------------------------------------------------------ what the text says
def sweep(finds, texts, pics=()):
    """{"texts": {place: text}, "docs": the documents read, "written": {term: [(meaning, place)]}, "letters": the same,
    "drawn": {term: [(meaning, place, the label it is in)]}}. pics: [(place, a picture's readings)] (picmeaning.read)."""
    import acrplace as AP
    flat, docs = {}, {}
    for where, text in texts:
        flat[where] = _flat(text)
        docs.setdefault(AP.doc_of(AG.place_of(where)), []).append((where, text))
    want, by = {}, {}                                           # a list's meaning is looked for by its longest word first
    for t, d in finds.items():
        for _k, _n, m in _listed(d):
            key = norm(m)
            if (t, key) not in want:
                want[(t, key)] = m
                by.setdefault(max(key.split(), key=len), []).append((t, key))
    written = {}
    for where, text in flat.items():
        line = norm(text)
        for w in set(line.split()) & set(by):
            left = []
            for t, key in by[w]:
                if f" {key} " in f" {line} ":
                    written.setdefault(t, []).append((want[(t, key)], where))
                else:
                    left.append((t, key))
            by[w] = left
    letters, terms = {}, {t: [] for t in finds if PH.letters(t)}
    for part in docs.values() if terms else ():
        for t, got in PH.of(part, terms).items():
            letters.setdefault(t, []).extend((r["definition"], r["where"]) for r in got if r["sure"])
    drawn, known = {}, {t: [m for _k, _n, m in _listed(finds[t])] for t in terms}
    for where, readings in pics if terms else ():
        for t, got in __import__("picmeaning").of(readings, known).items():
            drawn.setdefault(t, []).extend((r["definition"], where, r["label"]) for r in got)
    return {"texts": flat, "docs": set(docs), "written": written, "letters": letters, "drawn": drawn}


def _beside(d, swept):
    """[(kind, meaning, place, the sentence kept with it)]: what is written beside the term, one place a document."""
    import app_gui as A
    import acrplace as AP
    out, seen = [], set()
    rows = [(x.get("definition"), x.get("where"), x.get("sentence") or "") for x in d.get("custdef_all") or []]
    rows += [(x.get("definition"), x.get("where"), "") for x in list(d.get("text_defs") or []) + list(d.get("spelled") or [])]
    for m, where, said in rows:
        m, where = _usable(m), AG.place_of(where)
        doc = AP.doc_of(where)
        if not m or (norm(m), doc) in seen:
            continue
        seen.add((norm(m), doc))
        pic = not said and not swept["texts"].get(where, "").strip() and (doc in swept["docs"] or A.loc_kind(where) == "figure")
        out.append(("picture" if pic else "beside", m, where, said))
    return out


# ------------------------------------------------------------------ the review rows
def _source(kind, name, where="", meaning="", text="", near=""):
    at = _find(text, meaning, near) if text else None
    said, marks = sentence(text, *at) if at else (" ".join(text.split())[:MOST], [])
    return {"kind": kind, "name": name, "where": where, "said": " ".join(text[at[0]:at[1]].split()) if at else meaning if where else "",
            "words": said if at or kind == "beside" else "", "marks": marks}


def row(term, d, swept, left_out=()):
    got, skip = {}, {norm(m) for m in left_out}

    def add(meaning, src):
        key = norm(meaning)
        if key in skip:
            return
        mine = got.setdefault(key, {"definition": meaning, "sources": []})["sources"]
        if (src["kind"] in LISTS or sum(1 for x in mine if x["where"]) < PLACES) and not any(
                (x["kind"], x["name"], x["where"]) == (src["kind"], src["name"], src["where"]) for x in mine):
            mine.append(src)
    for kind, name, m in _listed(d):
        add(m, _source(kind, name))
    texts, beside = swept["texts"], _beside(d, swept)
    for kind, m, where, said in beside:
        add(m, _source(kind, "", where, m, _flat(said) or texts.get(where, ""), term))
    for m, where in swept["written"].get(term, ()):
        if not any(norm(m) == norm(x) and k == "beside" for k, x, _w, _s in beside):
            add(m, _source("written", "", where, m, texts[where]))
    if not any(k == "beside" for k, _m, _w, _s in beside):      # a meaning beside the term outranks any phrase
        for m, where in swept["letters"].get(term, ()):
            if not any(x["kind"] in LISTS for x in got.get(norm(m), {}).get("sources", ())):
                add(m, _source("letters", "", where, m, texts[where]))
        for m, where, label in swept["drawn"].get(term, ()):
            add(m, _source("picture", "", where, m, label))
    means = sorted(got.values(), key=_rank)
    group, note = _judge(means)
    return {"term": term, "group": group, "note": note, "meanings": means}


def _kinds(m):
    return {x["kind"] for x in m["sources"]}


def _both(m):
    return bool(_kinds(m) & set(LISTS) and _kinds(m) & {"beside", "written"})


def _rank(m):
    return (not _both(m), not (_kinds(m) & set(LISTS) and "picture" in _kinds(m)), min(ORDER.index(k) for k in _kinds(m)))


def _judge(means):
    if not means:
        return "none", ""
    kinds = _kinds(means[0])
    if len(means) > 1:
        if any(not _kinds(m) & set(LISTS) for m in means):
            return "check", DISAGREE
        n = sum(_both(m) for m in means)
        return "check", PIC_ONE if not n and "picture" in kinds else (SEVERAL, ONE, TWO)[min(2, n)]
    if _both(means[0]):
        return "strong", AGREE
    if kinds & set(LISTS):
        return "strong", UNSAID if kinds <= set(LISTS) else DRAWN if "picture" in kinds else ""
    if "beside" in kinds and any(x["kind"] == "beside" and x["marks"] for x in means[0]["sources"]):
        return "strong", NEW
    return "check", f"{LETTERS}. {NEW}" if "letters" in kinds else f"{PICTURE}. {NEW}" if kinds == {"picture"} else NEW


def rows(finds, swept, left_out=None):
    out = [row(t, d, swept, (left_out or {}).get(t, ())) for t, d in finds.items()]
    return sorted(out, key=lambda r: (GROUPS.index(r["group"]), r["term"].casefold(), r["term"]))
