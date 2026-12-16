"""Word's Not a term here answers (4.201.0, XS-B, open item 169; acronyms direction page "A wrong use or a scan mistake,
and excluding highlighted text in the app or in Word", design 4, his card XS4 2026-12-15 11:16 MT: "Both items, same
words"). Stationkeeper Macros (M-XS) writes each Not a term here... answer given in Word to not_here_word.json in the
effort's Stationkeeper Data; the app never writes that file (the first-use rule, FUD1). Format 1:
{"format": 1, "answers": [{"term", "where": "place" | "effort", "sentence", "document", "at"}]}.

The app reads it when the acronym page opens and after a scan (take): This effort is the card's Not a term in this effort;
This place only is matched by its sentence in the document named (each place of the term whose passage holds the
sentence is taken off, acrplace.not_here). Each answer is taken once (workspace not_here_word_taken). A term not found
yet waits for a later scan. A sentence found nowhere is left and listed once (workspace not_here_word_left). Never an
exclusion list. Rules only (No AI); nothing leaves the PC; no Qt."""
import json, os, re

import diag

FILE = "not_here_word.json"
FORMAT = 1                                   # formats.py "not here from word" (written by the macros only)
TAKEN = "not_here_word_taken"
LEFT = "not_here_word_left"
WHERE = ("place", "effort")


def path(effort_path):
    import effortdata as ED
    return os.path.join(ED.folder(effort_path), FILE)


def _norm(text):
    return " ".join(re.sub(r"[^\w\s]", " ", str(text or "")).casefold().split())


def ident(a):
    return f"{a['term']}|{a['where']}|{_norm(a.get('sentence'))}|{a.get('at', '')}"


def read(effort_path):
    """The answers, each a dict with a term and where; anything else in the file is passed over."""
    try:
        with open(path(effort_path), encoding="utf-8") as fh:
            got = json.load(fh).get("answers") or []
    except (OSError, ValueError, AttributeError):
        return []
    out = []
    for a in got if isinstance(got, list) else []:
        if isinstance(a, dict) and a.get("where") in WHERE and " ".join(str(a.get("term") or "").split()):
            a = dict(a, term=" ".join(str(a["term"]).split()))
            out.append(a)
    return out


def _same_doc(p, document):
    if not document:
        return True
    a, b = os.path.splitext(os.path.basename(p or ""))[0], os.path.splitext(os.path.basename(document))[0]
    return a.casefold() == b.casefold()


def _places(s, a, path_of, cache):
    """The page keys of the term whose passage holds the answer's sentence, in the document named."""
    import acrpages as AG
    import draftvols as DV
    import app_gui as A
    from skqt.whereview import parse_loc
    want = _norm(a.get("sentence"))
    if not want:
        return []
    keys = []
    for loc in (s.results.get(a["term"]) or {}).get("locations") or []:
        key = AG.place_of(loc)
        try:
            p = path_of(parse_loc(key)[0])
        except Exception:  # noqa: BLE001  a place whose file cannot be named
            diag.swallowed()
            continue
        if not p or not os.path.isfile(p) or not _same_doc(p, a.get("document")):
            continue
        if p not in cache:
            try:
                cache[p] = dict(A.typed_chunks(p))
            except Exception:  # noqa: BLE001  a file that cannot be read now
                diag.swallowed()
                cache[p] = {}
        text = cache[p].get(DV.chunk_label(p, key))
        if text is not None and want in _norm(text) and key not in keys:
            keys.append(key)
    return keys


def take(s, effort_path, path_of):
    """Word's answers not taken yet, taken in. Returns {"done": [terms], "left": [terms listed for the first time]}."""
    out = {"done": [], "left": []}
    if s is None or getattr(s, "ws", None) is None or not effort_path:
        return out
    answers = read(effort_path)
    if not answers:
        return out
    ws = s.ws
    taken, left = set(ws.get(TAKEN, []) or []), set(ws.get(LEFT, []) or [])
    cache = {}
    for a in answers:
        i, t = ident(a), a["term"]
        if i in taken or t not in s.results:
            continue
        if a["where"] == "effort":
            if s.effort is not None:
                s.set_status([t], "Not a term")
            else:
                s.exclude([t], True)
            __import__("acrlater").unmark(s, [t])
        else:
            keys = _places(s, a, path_of, cache)
            if not keys:
                if i not in left:
                    left.add(i)
                    out["left"].append(t)
                continue
            for k in keys:
                __import__("acrplace").not_here(s, [t], k)
        taken.add(i)
        out["done"].append(t)
    if out["done"] or out["left"]:
        ws.set(TAKEN, sorted(taken))
        ws.set(LEFT, sorted(left))
        s.save()
        diag.activity("not_here_word_taken", n=len(out["done"]))
    return out


def said(got):
    """The words for what was taken, or "" when nothing was."""
    parts = []
    if got.get("done"):
        parts.append(f"From Word, Not a term here: {', '.join(got['done'][:4])}" + ("..." if len(got["done"]) > 4 else "") + ".")
    if got.get("left"):
        parts.append(f"From Word, the words around it are no longer in the document, so it was left: {', '.join(got['left'][:4])}"
                     + ("..." if len(got["left"]) > 4 else "") + ".")
    return " ".join(parts)
