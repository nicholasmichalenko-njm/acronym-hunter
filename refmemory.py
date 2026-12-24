"""What cross-references point to, remembered (RF-3 of open item 270; claude/stationkeeper-cross-references-direction.md,
"References that hold, ranges, and fields by what they do"). Word's own reference is a field to a hidden bookmark (_Ref...);
when the bookmark is lost, this says which caption or heading it stood on, so it can go back under the same name.

  read(path)     a draft's own: a row for each hidden bookmark on a caption or heading that something points to: bookmark,
                 kind (Table, Figure..., or Heading), part (label: its label and number, number, words, after: all after the
                 number, all), words without the number, section, alike (how many of that kind have those words)
  kept(path)     {bookmark: the same}: what Update Field Codes in Stationkeeper Macros 1.67.0 left in the document,
                 in document variables named SK References, SK References 2...
  for_word(ws)   the newest filed drafts' rows, for a document with no memory of its own (partdata)
  strip(root)    takes the memory out of word/settings.xml for a copy that goes out
The macros' half is src/tools/SKW_RefMemory.bas. Rules only; nothing leaves the PC."""
import functools
import os
import re
import zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
VAR = "SK References"
_NAME = re.compile(r"^\s*(?:REF|PAGEREF|HYPERLINK)\s.*?(_Ref\w+)", re.I | re.S)
_NUM = r"(?:[IVX]+|[A-Z]|\d+)(?:[.\-\u2010-\u2013][A-Za-z0-9]+)*"
_CAP = re.compile(r"^([A-Za-z]+)[ \u00a0]+" + _NUM)
_LEAD = re.compile(r"^(?:Appendix|Attachment|Annex|Section|Volume|Chapter|Part)\s+(?:[IVX]+|[A-Z]|\d+(?:[.\-]\d+)*)(?=[.:\s]|$)|^\d+(?:\.\d+)*(?=[.:\s])")
_SEQ = re.compile(r"\s*SEQ\s", re.I)
_SKIP = re.compile(r"^(?:[.:]|\s)+")


def _parse(data):
    from lxml import etree
    return etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False))


def same(words):
    """Words as they are compared: no case, one kind of space, dash and apostrophe, no full stop at the end."""
    s = re.sub(r"[\u2010-\u2013]", "-", words or "").replace("\u2019", "'").replace("\u00b6", " ").replace("\u00a6", " ")
    s = " ".join(s.split()).lower()
    return s[:-1].strip() if s.endswith(".") else s


def _headings(z):
    """The ids of Word's own Heading 1 to 9."""
    if "word/styles.xml" not in z.namelist():
        return set()
    return {s.get(W + "styleId") for s in _parse(z.read("word/styles.xml")).iter(W + "style")
            if s.find(W + "name") is not None and re.fullmatch(r"heading [1-9]", (s.find(W + "name").get(W + "val") or "").lower())}


class _Para:
    __slots__ = ("text", "style", "num")

    def __init__(self, style):
        self.text, self.style, self.num = "", style, 0          # num: where the caption's own number ends


def _walk(body):
    """(paragraphs, {bookmark: [(para, at), (para, at), starts between paragraphs]}, fields' codes), as Word shows the text: what a
    field shows and not its code, without what is marked as deleted or moved away. A text box is read once, on its own."""
    paras, marks, ids, codes = [], {}, {}, []

    def go(box, i, stack):                                      # i: the paragraph box is in, or None between paragraphs
        for el in box:
            if not isinstance(el.tag, str):
                continue
            tag = el.tag[len(W):] if el.tag.startswith(W) else ""
            if tag in ("del", "moveFrom", "pPr", "rPr") or el.tag.endswith("}Fallback"):
                continue
            here = paras[i] if i is not None else None
            if tag == "p":
                ps = el.find(f"{W}pPr/{W}pStyle")
                paras.append(_Para(ps.get(W + "val") if ps is not None else ""))
                go(el, len(paras) - 1, stack)
            elif tag == "txbxContent":
                go(el, None, [])
            elif tag == "bookmarkStart":
                ids[el.get(W + "id")] = nm = el.get(W + "name") or ""
                marks[nm] = [_at(i), None, here is None]
            elif tag == "bookmarkEnd":
                nm = ids.get(el.get(W + "id"))
                if nm in marks and marks[nm][1] is None:
                    marks[nm][1] = _at(i)
            elif tag == "fldChar":
                k = el.get(W + "fldCharType")
                if k == "begin":
                    stack.append(["", False])
                elif k == "separate" and stack:
                    stack[-1][1] = True
                elif k == "end" and stack:
                    codes.append(stack.pop()[0])
                    if here is not None and _SEQ.match(codes[-1]) and not here.num:
                        here.num = len(here.text)
            elif tag == "instrText":
                if stack:
                    stack[-1][0] += el.text or ""
            elif tag in ("t", "tab", "br", "noBreakHyphen"):
                if here is not None and all(s[1] for s in stack):
                    here.text += (el.text or "") if tag == "t" else {"tab": "\t", "br": " "}.get(tag, "-")
            else:
                if tag == "hyperlink" and el.get(W + "anchor"):
                    codes.append("HYPERLINK \\l " + el.get(W + "anchor"))
                go(el, i, stack)
                if tag == "fldSimple":
                    codes.append(el.get(W + "instr") or "")
                    if here is not None and _SEQ.match(codes[-1]) and not here.num:
                        here.num = len(here.text)

    def _at(i):
        i = len(paras) - 1 if i is None else i
        return (i, len(paras[i].text)) if paras else (0, 0)
    go(body, None, [])
    return paras, marks, codes


def read(path):
    with zipfile.ZipFile(path) as z:
        heads, names = _headings(z), z.namelist()
        paras, marks, codes = _walk(_parse(z.read("word/document.xml")).find(W + "body"))
        for n in names:
            if re.fullmatch(r"word/(?:header\d*|footer\d*|footnotes|endnotes)\.xml", n):
                codes += _walk(_parse(z.read(n)))[2]
    wanted = {m.group(1) for m in map(_NAME.match, codes) if m}
    places, section = {}, ""
    for i, p in enumerate(paras):
        t = p.text.rstrip()
        if p.style in heads and t:
            m = _LEAD.match(t)
            lead = m.end() if m else 0
            words = _SKIP.sub("", t[lead:])
            at = len(t) - len(words)
            num = len(re.match(r"^(?:[A-Za-z]+\s+)?", t).group(0)) if m else 0
            places[i] = {"kind": "Heading", "words": words, "section": "", "spans": dict({"label": (0, lead), "number": (num, lead)} if lead else {}, all=(0, len(t)), words=(at, len(t)))}
            section = words or section
        elif p.num:
            m = _CAP.match(t[:p.num])
            if m and m.end() == p.num:
                words = _SKIP.sub("", t[p.num:])
                num = p.num - len(t[len(m.group(1)):p.num].lstrip())
                places[i] = {"kind": m.group(1), "words": words, "section": section,
                             "spans": {"label": (0, p.num), "number": (num, p.num), "all": (0, len(t)), "words": (len(t) - len(words), len(t)), "after": (p.num, len(t))}}
    alike = {}
    for c in places.values():
        k = (c["kind"].lower(), same(c["words"]))
        alike[k] = alike.get(k, 0) + 1
    out = []
    for nm in sorted(wanted):
        a, b, between = marks.get(nm) or (None, None, None)
        if a is None or b is None:
            continue
        if between or a[1] >= len(paras[a[0]].text) and a[0] < b[0]:   # it starts between two paragraphs, or at the very end of one
            a = (a[0] + 1, 0)
        if b[0] > a[0] and b[1] == 0:                           # it ends where the next paragraph starts
            b = (b[0] - 1, len(paras[b[0] - 1].text))
        c = places.get(a[0])
        if c is None or a[0] != b[0]:
            continue
        end = min(b[1], len(paras[a[0]].text.rstrip()))
        part = next((k for k in ("label", "number", "all", "words", "after") if c["spans"].get(k) == (a[1], end)), "")
        if part and same(c["words"]):
            out.append({"bookmark": nm, "kind": c["kind"], "part": part, "words": " ".join(c["words"].split()), "section": " ".join(c["section"].split()),
                        "alike": alike[(c["kind"].lower(), same(c["words"]))]})
    return out


def _nth(base, nm):
    """Which of a memory's variables this is (SK References, SK References 2...); 0 when it is not one of them."""
    m = re.fullmatch(re.escape(base) + r"(?: ([2-9]|[1-9]\d+))?", nm or "")
    return int(m.group(1) or 1) if m else 0


def joined(path, base):
    """The text a document remembers under a name, its variables put together. "" for none."""
    try:
        with zipfile.ZipFile(path) as z:
            root = _parse(z.read("word/settings.xml"))
    except (KeyError, OSError, zipfile.BadZipFile, SyntaxError):      # SyntaxError: lxml's own error for a damaged part
        return ""
    got = {}
    for v in root.iter(W + "docVar"):
        n = _nth(base, v.get(W + "name"))
        if n:
            got[n] = v.get(W + "val") or ""
    text, k = "", 1
    while got.get(k):                                       # up to the first one missing, as the macros read it
        text, k = text + got[k], k + 1
    return text


def kept(path):
    rows = joined(path, VAR).split("\u00b6")
    if rows[0] != "1":
        return {}
    out = {}
    for r in rows[1:]:
        f = r.split("\u00a6")
        if len(f) >= 6:
            out[f[0]] = {"bookmark": f[0], "kind": f[1], "part": f[2], "words": f[3], "section": f[4], "alike": int(f[5]) if f[5].isdigit() else 0}
    return out


def strip(root, base=VAR):
    """A memory taken out of a settings part. Returns how many variables went."""
    n = 0
    for v in list(root.iter(W + "docVar")):
        if _nth(base, v.get(W + "name")):
            box = v.getparent()
            box.remove(v)
            n += 1
            if len(box) == 0:
                box.getparent().remove(box)
    return n


@functools.lru_cache(maxsize=64)
def _rows(path, _print):
    try:
        return tuple(read(path))
    except Exception:  # noqa: BLE001  a draft that can't be read has nothing to offer
        import diag
        diag.swallowed()
        return ()


def _drafts(ws):
    import docversions as DVS
    import draftvols as DV
    out = []
    for p in DV.marked(ws) if ws is not None else []:
        try:
            out.append((p, DVS.sha256_cached(p)))
        except OSError:
            continue
    return out


def print_of(ws):
    """What the drafts are now: it changes when one is filed or renamed."""
    return sorted([os.path.basename(p), h] for p, h in _drafts(ws))


def for_word(ws):
    return [dict(r, draft=os.path.basename(p)) for p, h in _drafts(ws) for r in _rows(p, h)]


def was(m):
    """What a lost bookmark stood on, in words."""
    return ("the heading " if m["kind"] == "Heading" else f"the {m['kind']} ") + f'"{m["words"]}"'
