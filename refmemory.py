"""What cross-references point to, remembered (RF-3 of open item 270; claude/stationkeeper-cross-references-direction.md,
"References that hold, ranges, and fields by what they do"). Word's own reference is a field to a hidden bookmark (_Ref...);
when the bookmark is lost, this says which caption or heading it stood on, so it can go back under the same name.

  read(path)     a draft's own: a row for each hidden bookmark on a caption or heading that something points to: bookmark,
                 kind (Table, Figure..., or Heading), part (label: its label and number, number, words, after: all after the
                 number, all), words without the number, section, alike (how many of that kind have those words)
  kept(path)     {bookmark: the same}: what Fix Numbers in Stationkeeper Macros 1.67.0 left in the document,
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
_VAR = re.compile(r"^SK References(?: (\d+))?$")
_NAME = re.compile(r"^\s*(?:REF|PAGEREF|HYPERLINK)\s.*?(_Ref\w+)", re.I | re.S)
_NUM = r"(?:[A-Z]|\d+|[IVX]+)(?:[.\-\u2010-\u2013][A-Za-z0-9]+)*"
_CAP = re.compile(r"^([A-Za-z]+)[ \u00a0]+" + _NUM)
_LEAD = re.compile(r"^(?:Appendix|Attachment|Annex|Section|Volume|Chapter|Part)\s+(?:[A-Z]|\d+(?:[.\-]\d+)*)(?=[.:\s]|$)|^\d+(?:\.\d+)*(?=[.:\s])")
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
    __slots__ = ("text", "style", "num", "listed")

    def __init__(self, style, listed):
        self.text, self.style, self.num, self.listed = "", style, 0, listed      # num: where the caption's own number ends


def _walk(body):
    """(paragraphs, {bookmark: [(para, at), (para, at)]}, fields' codes), as Word shows the text: what a field shows and not its code,
    without what is marked as deleted."""
    paras, marks, ids, codes, stack = [], {}, {}, [], []
    for el in body.iter(W + "p", W + "t", W + "tab", W + "br", W + "noBreakHyphen", W + "fldChar", W + "instrText", W + "fldSimple",
                        W + "hyperlink", W + "bookmarkStart", W + "bookmarkEnd"):
        tag = el.tag[len(W):]
        if tag == "p":
            ps = el.find(f"{W}pPr/{W}pStyle")
            paras.append(_Para(ps.get(W + "val") if ps is not None else "", False))
            continue
        at = (len(paras) - 1, len(paras[-1].text)) if paras else (0, 0)
        if tag == "bookmarkStart":
            ids[el.get(W + "id")] = el.get(W + "name") or ""
            marks[el.get(W + "name") or ""] = [at, None, el.getparent().tag != W + "p"]
        elif tag == "bookmarkEnd":
            nm = ids.get(el.get(W + "id"))
            if nm in marks and marks[nm][1] is None:
                marks[nm][1] = at
        elif tag == "fldSimple":
            codes.append(el.get(W + "instr") or "")
        elif tag == "hyperlink":
            if el.get(W + "anchor"):
                codes.append("HYPERLINK \\l " + el.get(W + "anchor"))
        elif tag == "fldChar":
            k = el.get(W + "fldCharType")
            if k == "begin":
                stack.append(["", False])
            elif k == "separate" and stack:
                stack[-1][1] = True
            elif k == "end" and stack:
                code = stack.pop()[0]
                codes.append(code)
                if paras and re.match(r"\s*SEQ\s", code, re.I) and not paras[-1].num:
                    paras[-1].num = len(paras[-1].text)
        elif tag == "instrText":
            if stack:
                stack[-1][0] += el.text or ""
        elif paras and not any(not s[1] for s in stack):
            if tag == "tab" and el.getparent().tag != W + "r":
                continue                                        # a tab stop, not a tab
            paras[-1].text += (el.text or "") if tag == "t" else "-" if tag == "noBreakHyphen" else "\t" if tag == "tab" else " "
    return paras, marks, codes


def read(path):
    with zipfile.ZipFile(path) as z:
        heads, names = _headings(z), z.namelist()
        paras, marks, codes = _walk(_parse(z.read("word/document.xml")))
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
        a, b, _o = marks.get(nm) or (None, None, None)
        if a is None or b is None:
            continue
        if _o or a[1] >= len(paras[a[0]].text) and a[0] < b[0]:   # it starts between two paragraphs, or at the very end of one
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


def kept(path):
    try:
        with zipfile.ZipFile(path) as z:
            root = _parse(z.read("word/settings.xml"))
    except (KeyError, OSError, zipfile.BadZipFile):
        return {}
    got = {}
    for v in root.iter(W + "docVar"):
        m = _VAR.match(v.get(W + "name") or "")
        if m:
            got[int(m.group(1) or 1)] = v.get(W + "val") or ""
    rows = "".join(got[k] for k in sorted(got)).split("\u00b6")
    if rows[0] != "1":
        return {}
    out = {}
    for r in rows[1:]:
        f = r.split("\u00a6")
        if len(f) >= 6:
            out[f[0]] = {"bookmark": f[0], "kind": f[1], "part": f[2], "words": f[3], "section": f[4], "alike": int(f[5]) if f[5].isdigit() else 0}
    return out


def strip(root):
    """The memory taken out of a settings part. Returns how many variables went."""
    n = 0
    for v in list(root.iter(W + "docVar")):
        if _VAR.match(v.get(W + "name") or ""):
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
    """What the drafts are now: it changes when one is filed."""
    return sorted(h for _p, h in _drafts(ws))


def for_word(ws):
    return [dict(r, draft=os.path.basename(p)) for p, h in _drafts(ws) for r in _rows(p, h)]


def was(m):
    """What a lost bookmark stood on, in words."""
    return ("the heading " if m["kind"] == "Heading" else f"the {m['kind']} ") + f'"{m["words"]}"'
