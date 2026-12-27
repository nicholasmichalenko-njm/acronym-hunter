"""A Word copy of the new draft with the lost edits put back (4.358.0, ID-1 and ID-2; claude/stationkeeper-documents-hub-direction.md,
"When a new draft comes in: lost edits and old pictures"; his pick 2026-12-27, "A Word copy with the edits put back").

Each lost edit is a tracked change, only the words that differ, in the look of the words around it. Where both drafts
changed a sentence nothing is edited: a comment shows both. An edit that would break a live reference, or needs a table row
of its own, is a comment too. An old picture is swapped the same way, with a comment (oldpics.py). The comments are
Stationkeeper's (setupcomments), so Submission Check finds one left behind. The drafts themselves are only read.

write(path, out, reads, edits, names, pics=()) -> {"put", "said", "pictures"}
  reads, edits: draftlost's; the last read is the new draft (path). names: what each read is called ("Draft 2").
  put: edits written as tracked changes; said: edits left to a comment; pictures: swapped.
Rules only (No AI); nothing leaves the PC."""
import copy, datetime, difflib, os, re, zipfile

from lxml import etree

import acrfix as F
import draftlost as DL
import setupcomments as SC

AUTHOR = SC.AUTHOR
_TOKEN = re.compile(r"\w+|\s+|[^\w\s]")


# ------------------------------------------------------------------ the words that differ
def _tokens(s, spans):
    """[(what is compared, from, to)] of a sentence, places counted in its paragraph; a number Word writes is one piece."""
    out, i = [], s["a"]

    def text(a, b):
        raw = s["raw"][a - s["a"]:b - s["a"]]
        for m in _TOKEN.finditer(raw):
            t = m.group(0)
            out.append((" " if t.isspace() else t.translate(DL._QUOTES), a + m.start(), a + m.end()))
    for a, b in spans:
        a, b = max(a, s["a"]), min(b, s["b"])
        if a < b:
            text(i, a)
            out.append((DL.MARK, a, b))
            i = b
    text(i, s["b"])
    return out


def _changes(now, fresh, spans, fresh_spans):
    """[(from, to, words)] that make the sentence now read as fresh; None when a live number would have to go. The second
    answer is whether a number Word wrote there comes back as typed words."""
    x, y = _tokens(now, spans), _tokens(fresh, fresh_spans)
    ops = [list(o[1:]) for o in difflib.SequenceMatcher(None, [t[0] for t in x], [t[0] for t in y], autojunk=False).get_opcodes() if o[0] != "equal"]
    joined = []
    for o in ops:                                         # two changed words with a space between are one change
        if joined and all(t[0] == " " for t in x[joined[-1][1]:o[0]]):
            joined[-1][1], joined[-1][3] = o[1], o[3]
        else:
            joined.append(o)
    out, typed = [], False
    for i1, i2, j1, j2 in joined:
        if any(t[0] == DL.MARK for t in x[i1:i2]):
            return None, False
        typed = typed or any(t[0] == DL.MARK for t in y[j1:j2])
        a = x[i1][1] if i1 < len(x) else now["b"]
        b = x[i2 - 1][2] if i2 > i1 else a
        out.append((a, b, _plain("".join(fresh["raw"][t[1] - fresh["a"]:t[2] - fresh["a"]] for t in y[j1:j2]))))
    return out, typed


def _plain(raw):
    return re.sub(r"[\t\x0b]", " ", F.show(raw))


# ------------------------------------------------------------------ what a comment says
def _said(e, names, new):
    them, us = names[e["draft"]], names[new]
    if e["state"] == DL.BOTH:
        if e["kind"] == DL.CUT:
            return f"{them} cut this sentence and {us} changed it. Keep it or cut it.\nIt read: \u201c{e['old']}\u201d"
        if e["n"] is None:
            return f"{them} changed a sentence here that {us} no longer has.\n{them}: \u201c{e['new']}\u201d"
        return (f"Both drafts changed this. This copy keeps {us}'s words.\n{them}: \u201c{e['new']}\u201d\n{us}: \u201c{e['now']}\u201d"
                + (f"\nBefore both: \u201c{e['old']}\u201d" if e["old"] else ""))
    if e["kind"] == DL.ADDED:
        return f"{them} added this near here, and {us} does not have it. It could not be put back by itself.\n{them}: \u201c{e['new']}\u201d"
    if e["kind"] == DL.CUT:
        return f"{them} cut this sentence, and it is back in {us}. It holds a live reference, so it was not cut here.\n\u201c{e['old']}\u201d"
    return f"{them}'s edit is not in {us}. It changes a live reference, so it was not put back by itself.\n{them}: \u201c{e['new']}\u201d"


TYPED = "The number in the words put back here is typed. Make it a live reference in Word."


# ------------------------------------------------------------------ the document
def _style_ids(parts):
    try:
        root = etree.fromstring(parts["word/styles.xml"], parser=SC._parser())
    except (KeyError, etree.XMLSyntaxError):
        return set()
    return {s.get(F._w("styleId")) for s in root.iter(F._w("style"))}


def _mark_paragraph(p, tag, ids, when):
    """The paragraph's own mark as inserted or deleted, so it comes or goes with its words."""
    ppr = p.find("w:pPr", F.NS)
    if ppr is None:
        ppr = etree.Element(F._w("pPr"))
        p.insert(0, ppr)
    rpr = ppr.find("w:rPr", F.NS)
    if rpr is None:
        rpr = etree.Element(F._w("rPr"))
        late = next((x for x in ppr if x.tag in (F._w("sectPr"), F._w("pPrChange"))), None)
        late.addprevious(rpr) if late is not None else ppr.append(rpr)
    rpr.insert(0, F._mark(tag, ids, AUTHOR, when))


def _new_paragraph(anchor, style, known, text, ids, when):
    """A paragraph of its own, inserted, in the style the other draft gave it when this one has that style."""
    p = etree.Element(F._w("p"))
    ps = anchor.find("w:pPr/w:pStyle", F.NS)
    same = (ps.get(F._w("val")) if ps is not None else "") == style and not F._in_table(anchor)
    look = None
    if same and anchor.find("w:pPr", F.NS) is not None:
        ppr = copy.deepcopy(anchor.find("w:pPr", F.NS))
        for t in ("sectPr", "pPrChange", "rPr"):
            for x in ppr.findall(f"w:{t}", F.NS):
                ppr.remove(x)
        p.append(ppr)
    elif style in known:
        etree.SubElement(etree.SubElement(p, F._w("pPr")), F._w("pStyle")).set(F._w("val"), style)
    if same:
        atoms = F._atoms(anchor)
        look = atoms[0][0].find("w:rPr", F.NS) if atoms else None
    _mark_paragraph(p, "ins", ids, when)
    ins = F._mark("ins", ids, AUTHOR, when)
    r = etree.SubElement(ins, F._w("r"))
    keep = [copy.deepcopy(x) for x in (look if look is not None else ()) if x.tag in (F._w("rFonts"), F._w("sz"), F._w("szCs"))]
    if keep:
        etree.SubElement(r, F._w("rPr")).extend(keep)
    t = etree.SubElement(r, F._w("t"))
    t.text = text
    t.set(F.XML_SPACE, "preserve")
    p.append(ins)
    return p


def _holder(p):
    """What a new paragraph goes after: the paragraph, or the whole table it is in."""
    tables = [a for a in p.iterancestors() if a.tag == F._w("tbl")]
    return tables[-1] if tables else p


def _whole(p):
    """The paragraph can go with its words: nothing but text in it, not a cell's own, not the end of a section."""
    if F._in_table(p) or p.find("w:pPr/w:sectPr", F.NS) is not None:
        return False
    return not any(True for _x in p.iter(F._w("drawing"), F._w("pict"), F._w("object")))


def write(path, out, reads, edits, names, pics=()):
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        parts = {i.filename: z.read(i) for i in infos}
    root = etree.fromstring(parts["word/document.xml"], parser=SC._parser())
    paras, ids, known = F._paras(root), F._Ids(root), _style_ids(parts)
    when = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
    new = len(reads) - 1
    N, fields = reads[new]["sents"], reads[new]["fields"]
    did, says, work, fresh_paras = {"put": 0, "said": 0, "pictures": 0}, [], [], []

    def say(e, n):
        says.append((paras[N[n]["para"]] if n is not None and N else paras[0], _said(e, names, new)))
        did["said"] += 1

    def live(s):
        return any(a < s["b"] and s["a"] < b for a, b in fields.get(s["para"], ()))
    cuts = {}
    for e in edits:
        L = reads[e["leaf"]]
        how, at = e["place"]
        if e["state"] == DL.BOTH or how in ("near", "none"):
            say(e, at)
        elif e["kind"] == DL.CHANGED:
            s, f = N[e["n"]], L["sents"][e["l"]]
            ch, typed = _changes(s, f, fields.get(s["para"], ()), L["fields"].get(f["para"], ()))
            if ch is None:
                say(e, e["n"])
                continue
            for a, b, words in ch:
                if words:
                    work.append((s["para"], b, len(work), "swap" if b > a else "ins", words))
                if b > a:
                    work.append((s["para"], a, len(work), "del", b))
            if typed:
                says.append((paras[s["para"]], TYPED))
            did["put"] += 1
        elif e["kind"] == DL.CUT:
            if live(N[e["n"]]):
                say(e, e["n"])
                continue
            cuts.setdefault(N[e["n"]]["para"], set()).add(e["n"])
            did["put"] += 1
        else:
            f = L["sents"][e["l"]]
            if how == "new":
                last = fresh_paras[-1] if fresh_paras else None
                if last and last["key"] == (e["leaf"], f["para"]):
                    last["text"] += " " + _plain(f["raw"])
                else:
                    fresh_paras.append({"key": (e["leaf"], f["para"]), "after": paras[N[at]["para"]], "style": f["style"], "text": _plain(f["raw"])})
            else:
                s = N[at]
                words = (" " + _plain(f["raw"])) if how == "after" else (_plain(f["raw"]) + " ")
                work.append((s["para"], s["b"] if how == "after" else s["a"], len(work), "ins", words))
            did["put"] += 1
    gone = []
    for i, ns in cuts.items():                            # sentences cut again: with the space beside them, or the paragraph
        here = [k for k, s in enumerate(N) if s["para"] == i]
        text = F._text(paras[i])
        if set(here) == ns and not any(w[0] == i for w in work) and _whole(paras[i]):
            work.append((i, 0, len(work), "del", len(text)))
            gone.append(paras[i])
            continue
        for k in sorted(ns):
            a, b = N[k]["a"], N[k]["b"]
            if k + 1 in here:
                b = N[k + 1]["a"]
            elif k - 1 in here:
                a = N[k - 1]["b"]
            work.append((i, a, len(work), "del", b))
    for i, at, _k, kind, what in sorted(work, key=lambda x: x[:3], reverse=True):
        if kind != "del":
            look = next((r.find("w:rPr", F.NS) for r, _t, a, b in F._atoms(paras[i]) if a < at <= b), None) if kind == "swap" else None
            ins = F.insert(paras[i], at, what, ids, AUTHOR, when)
            if kind == "swap":                            # words in place of others look like the ones they replace
                r = ins[0]
                for x in r.findall("w:rPr", F.NS):
                    r.remove(x)
                if look is not None:
                    r.insert(0, copy.deepcopy(look))
        else:
            F.delete(paras[i], at, what, ids, AUTHOR, when)
    for p in gone:
        _mark_paragraph(p, "del", ids, when)
    tail = {}
    for f in fresh_paras:
        host = _holder(f["after"])
        p = _new_paragraph(f["after"], f["style"], known, f["text"], ids, when)
        tail.get(host, host).addnext(p)
        tail[host] = p
    if pics:
        import oldpics as OP
        for q in pics:
            at = OP.swap(root, parts, q, ids, AUTHOR, when)
            if at is not None:
                did["pictures"] += bool(at[1])
                says.append((at[0], OP.said(q, at[1])))
    parts["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    index = {p: i for i, p in enumerate(F._paras(root))}
    by = {}
    for p, text in says:
        by.setdefault(index.get(p, 0), []).append(text)
    _save(out, infos, parts, by)
    return did


def _save(out, infos, parts, comments):
    tmp = out + ".part"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for i in infos:
                z.writestr(i, parts[i.filename], compress_type=i.compress_type)
            for n in parts:
                if n not in {i.filename for i in infos}:
                    z.writestr(n, parts[n])
        if comments:
            SC.add_at(tmp, comments)
        os.replace(tmp, out)
    finally:
        for p in (tmp, tmp + ".part"):
            if os.path.exists(p):
                os.remove(p)
