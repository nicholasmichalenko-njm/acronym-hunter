"""Edits a new draft lost (4.358.0, ID-1; claude/stationkeeper-documents-hub-direction.md, "When a new draft comes in: lost
edits and old pictures"). Two people edit one draft, and the file that comes back later was made from the older one: the
edits of the draft in between are gone without a word.

The draft a file was made from is the earlier one it differs from least (a tie goes to the later one). The edits looked for
are those between the draft both share and the later one. An edit is lost where the new draft still has the old sentence;
a sentence both changed is "both"; an edit that is already there, or a sentence that only moved, is not said. A sentence
that was only added, and is missing with nothing else lost, is "maybe" (it may have been cut on purpose).
Numbers Word writes itself (a reference, a caption's number, a page) are read as one mark, so renumbering is no edit; curly
and straight quotes are the same. Formatting alone is no edit. The drafts are only read.

read(path) -> {"path", "sents": [{"key", "text", "raw", "para", "a", "b", "section", "table", "style"}], "fields": {para: [(a, b)]}}
made_from(reads) -> for each draft, oldest first, the index of the one it was made from (None for the first)
lost(reads, open_=()) -> {"made_from": index or None, "edits": [...]} for the last draft
  open_: earlier drafts whose own lost edits are not settled yet; what the new draft took over from them is said again
  an edit: {"kind": changed | added | cut, "state": lost | maybe | both, "old", "new", "now", "section", "draft": the draft
  that made it, "key", "n": its sentence in the new draft or None, "leaf", "l": its sentence in the draft that holds it,
  "place": ("after" | "before" | "new" | "near" | "none", sentence of the new draft)}
Rules only (No AI); nothing leaves the PC."""
import collections, difflib, hashlib, re, zipfile

from lxml import etree

import acrfix as F
from docversions import _own_words, same_sentence
from onpurpose import _END

MARK = "\ufffc"                                           # one number Word writes itself
OWN = {"REF", "PAGEREF", "NOTEREF", "SEQ", "STYLEREF", "PAGE", "NUMPAGES", "SECTION", "SECTIONPAGES", "DATE", "TIME",
       "SAVEDATE", "PRINTDATE", "CREATEDATE", "FILENAME", "DOCPROPERTY", "DOCVARIABLE"}
ALIKE = 0.5                                              # the same sentence, changed (docversions.same_sentence)
CHANGED, ADDED, CUT = "changed", "added", "cut"
LOST, MAYBE, BOTH = "lost", "maybe", "both"
_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " "})


# ------------------------------------------------------------------ reading a draft
def _own(instr):
    return (instr.split() or [""])[0].upper() in OWN


def _numbers(paras):
    """The text pieces that show a number Word writes itself, over every paragraph (a field may run on into the next)."""
    out, stack = set(), []
    fld, instr, w_t, simple = F._w("fldChar"), F._w("instrText"), F._w("t"), F._w("fldSimple")
    for p in paras:
        for el in p.iter(fld, instr, w_t, simple):
            if el.tag == fld:
                how = el.get(F._w("fldCharType"))
                if how == "begin":
                    stack.append(["", False])
                elif stack and how == "separate":
                    stack[-1][1] = True
                elif stack and how == "end":
                    stack.pop()
            elif el.tag == instr:
                if stack and not stack[-1][1]:
                    stack[-1][0] += el.text or ""
            elif el.tag == simple:
                if _own(el.get(F._w("instr")) or ""):
                    out.update(el.iter(w_t))
            elif any(sep and _own(code) for code, sep in stack):
                out.add(el)
    return out


def _spans(p, numbers):
    out = []
    for _r, t, a, b in F._atoms(p):
        if t in numbers and b > a:
            if out and out[-1][1] == a:
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
    return out


def key_of(text, spans=(), at=0):
    """A sentence as it is compared: its words, each number Word writes itself as one mark. at: where text starts in spans."""
    out, i = "", 0
    for a, b in spans:
        a, b = max(a - at, 0), min(b - at, len(text))
        if a < b:
            out += text[i:a] + MARK
            i = b
    return " ".join(F.show(out + text[i:]).translate(_QUOTES).split())


def read(path):
    import firstusestart as FS
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
        styles = FS.styles(z)
    paras = F._paras(root)
    kinds = FS.layout(paras, styles)
    numbers = _numbers(paras)
    sents, fields, section = [], {}, ""
    for i, p in enumerate(paras):
        if kinds[i] == "toc" or F._in_figure(p):
            continue
        tx = F._text(p)
        if not tx.strip():
            continue
        if kinds[i].startswith("heading"):
            section = " ".join(F.show(tx).split())
        spans = _spans(p, numbers)
        if spans:
            fields[i] = spans
        table = F._in_table(p)
        ps = p.find("w:pPr/w:pStyle", F.NS)
        style = ps.get(F._w("val")) if ps is not None else ""
        cuts = [0] + [m.end() for m in _END.finditer(tx)] + [len(tx)]
        for a, b in zip(cuts, cuts[1:]):
            piece = tx[a:b]
            b = a + len(piece.rstrip())
            a += len(piece) - len(piece.lstrip())
            key = key_of(tx[a:b], spans, a)
            if re.search(r"\w", key):
                sents.append({"key": key, "text": " ".join(F.show(tx[a:b]).split()), "raw": tx[a:b], "para": i, "a": a, "b": b,
                              "section": section, "table": table, "style": style})
    return {"path": path, "sents": sents, "fields": fields}


# ------------------------------------------------------------------ which draft it was made from
def _count(r):
    return collections.Counter(s["key"] for s in r["sents"])


def made_from(reads):
    counts, out = [_count(r) for r in reads], []
    for i, c in enumerate(counts):
        best = None
        for j in range(i):
            d = sum((c - counts[j]).values()) + sum((counts[j] - c).values())
            if best is None or d <= best[0]:
                best = (d, j)
        out.append(best[1] if best else None)
    return out


def _line(parents, i):
    """The draft and every one it goes back to."""
    out = []
    while i is not None:
        out.append(i)
        i = parents[i]
    return out


# ------------------------------------------------------------------ two drafts, sentence by sentence
def pairs(a, b):
    """{i: (j, same)}: each sentence of a with its own in b, unchanged or changed. One left out is cut (or added)."""
    A, B, out = [s["key"] for s in a], [s["key"] for s in b], {}
    words = {}

    def own(k):
        if k not in words:
            words[k] = _own_words(k)
        return words[k]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == "equal":
            out.update({i1 + k: (j1 + k, True) for k in range(i2 - i1)})
        if op != "replace":
            continue
        if i2 - i1 == j2 - j1 and all(s["table"] for s in a[i1:i2] + b[j1:j2]):     # cells: by their place
            out.update({i1 + k: (j1 + k, A[i1 + k] == B[j1 + k]) for k in range(i2 - i1)})
            continue
        used = set()
        for i in range(i1, i2):
            best, score = None, 0.0
            for j in range(j1, j2):
                if j in used:
                    continue
                wa, wb = own(A[i]), own(B[j])
                if wa and wb and len(wa & wb) / len(wa | wb) < 0.4:
                    continue
                m = difflib.SequenceMatcher(None, A[i], B[j], autojunk=False)
                if m.quick_ratio() > score and m.ratio() > score:
                    best, score = j, m.ratio()
            if best is not None and score >= ALIKE:
                used.add(best)
                out[i] = (best, False)
    return out


def _ops(a, b):
    """What changed from sentence a to b, word by word."""
    x, y = a.split(), b.split()
    return {(i1, i2, tuple(y[j1:j2])) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes()
            if op != "equal"}


# ------------------------------------------------------------------ what was lost
def lost(reads, open_=()):
    parents = made_from(reads)
    n = len(reads) - 1
    out = {"made_from": parents[n] if reads else None, "edits": []}
    if n < 2:                                             # with one earlier draft there is nothing in between to lose
        return out
    mine = _line(parents, n)
    others = [i for i in range(n) if i not in mine]
    ends = [i for i in others if not any(parents[k] == i for k in others)]
    ends = [i for i in ends if i > parents[n] or any(o in mine and i < o for o in open_)]
    seen = collections.Counter()
    for end in ends:
        way = _line(parents, end)
        base = next(i for i in way if i in mine)
        way = way[:way.index(base)][::-1]                 # from the draft both share to this one
        for e in _between(reads, base, end, n):
            e["draft"] = _who(reads, way, e)
            e["leaf"] = end
            e["key"] = hashlib.sha1("|".join((e["kind"], e.pop("_old"), e.pop("_new"))).encode()).hexdigest()[:12]
            seen[(end, e["key"])] += 1
            if seen[(end, e["key"])] > 1:                 # the same change made in two places
                e["key"] += f"-{seen[(end, e['key'])]}"
            if e["key"] not in {x["key"] for x in out["edits"]}:
                out["edits"].append(e)
    out["edits"].sort(key=lambda e: e.pop("_at"))
    return out


def _who(reads, way, e):
    """The first draft on the way that has the edit."""
    for i in way:
        keys = {s["key"] for s in reads[i]["sents"]}
        if (e["_new"] in keys) if e["_new"] else (e["_old"] not in keys):
            return i
    return way[-1]


def _between(reads, base, end, new):
    A, L, N = (reads[i]["sents"] for i in (base, end, new))
    cA, cL, cN = (_count(reads[i]) for i in (base, end, new))
    al, an, ln = pairs(A, L), pairs(A, N), pairs(L, N)
    out = []

    def near(i):
        """The new draft's sentence closest before A's sentence i (after it when there is none)."""
        for k in list(range(i - 1, -1, -1)) + list(range(i + 1, len(A))):
            if k in an:
                return an[k][0]
        return None

    def put(kind, state, old, fresh, j, at, l, place, section):
        out.append({"kind": kind, "state": state, "old": old["text"] if old else "", "new": fresh["text"] if fresh else "",
                    "now": N[j]["text"] if j is not None else "", "section": section, "n": j, "l": l, "place": place,
                    "_old": old["key"] if old else "", "_new": fresh["key"] if fresh else "", "_at": at})
    for i, s in enumerate(A):
        l, same = al.get(i, (None, False))
        if same:
            continue
        if cL[s["key"]] >= cA[s["key"]]:                  # it only moved; what stands here now is an added one
            al.pop(i, None)
            continue
        fresh = L[l] if l is not None and cL[L[l]["key"]] > cA[L[l]["key"]] else None
        if fresh and cN[fresh["key"]] >= cL[fresh["key"]]:
            continue                                      # the new draft has it
        j, as_was = an.get(i, (None, False))
        kind = CHANGED if fresh else CUT
        if j is None:
            if fresh and cN[s["key"]] < cA[s["key"]]:     # changed there, cut here
                k = near(i)
                put(kind, BOTH, s, fresh, None, -1 if k is None else k + .5, l, ("near", k), s["section"])
            continue
        state = LOST
        if not as_was:
            theirs, ours = _ops(s["key"], fresh["key"]) if fresh else set(), _ops(s["key"], N[j]["key"])
            if fresh and theirs <= ours:
                continue                                  # it is there, beside another change to the sentence
            if not (fresh and ours <= theirs):
                state = BOTH
        put(kind, state, s, fresh, j, j, l, ("at", j), N[j]["section"])
    held = {l for l, _s in al.values()}
    taken = {j for j, _s in an.values()}
    own = [(j, _own_words(N[j]["key"])) for j in range(len(N)) if j not in taken]
    for l, s in enumerate(L):
        if l in held or cA[s["key"]] >= cL[s["key"]] or cN[s["key"]] >= cL[s["key"]]:
            continue
        words = _own_words(s["key"])                      # the words first: comparing letters is slow
        alike = next((j for j, w in own if not (w and words and len(w & words) / len(w | words) < 0.4)
                      and same_sentence(s["key"], N[j]["key"], ALIKE)), None)
        if alike is not None:
            put(ADDED, BOTH, None, s, alike, alike, l, ("at", alike), N[alike]["section"])
            continue
        place = _place(L, l, ln)
        at = -1 if place[1] is None else place[1] + (-.5 if place[0] == "before" else .5)
        put(ADDED, LOST, None, s, None, at + l * 1e-6, l, place, s["section"])
    if not any(e["state"] == LOST and e["kind"] != ADDED for e in out):
        for e in out:
            e["state"] = MAYBE if e["state"] == LOST else e["state"]
    return out


def _place(L, l, ln):
    """Where a sentence of the other draft goes in the new one: in its paragraph beside the sentence it stood next to, else
    as a paragraph of its own after the one before it."""
    para = L[l]["para"]
    k = l - 1
    while k >= 0 and L[k]["para"] == para:
        if k in ln:
            return "after", ln[k][0]
        k -= 1
    m = l + 1
    while m < len(L) and L[m]["para"] == para:
        if m in ln:
            return "before", ln[m][0]
        m += 1
    near = next((ln[i][0] for i in list(range(k, -1, -1)) + list(range(m, len(L))) if i in ln), None)
    if near is None:
        return "none", None
    if L[l]["table"] or not any(i in ln for i in range(k + 1)):
        return "near", near
    return "new", near
