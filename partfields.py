"""The captions and page numbers inside a template's Quick Parts, written from Formatting (QP-1, open item 269).

  write(pkg, std)        in every Quick Part: a caption gets the fields, separator and spacing of the caption rule its
                         number belongs to (a typed number becomes fields showing the same number); PAGE carries no format
                         and no chapter in front of it, because the section numbers the pages; a page setup inside a part
                         has the body's page number format
  misfits(path, std)     [(Quick Part, why)]: the parts of a made template that do not fit it. Read-only
  fix_caption(p, ...)    one paragraph: "fixed", "" when it is right or is no caption, "no label" when it is left alone

Words, tables, fills, merges and widths are never touched. Rules only; nothing leaves the PC."""
import copy
import re

from lxml import etree
from prodengine.engine.ops import glossary as G
from prodengine.engine.ordered import insert_ordered, q
from prodengine.engine.pkg import NS, Package
from prodengine.pe.fixes2 import _field_runs, caption_instrs

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
AFTER = {"period_tab": ".\t", "period_space": ". ", "tab": "\t", "colon_space": ": "}
FIELD, OTHER = "\ufffc", "\ufffd"          # one mark each in the paragraph's text for a field, and for anything not text
BREAKS = r"[ \u00a0]"


# ------------------------------------------------------------------ a paragraph as characters and fields
class _Text:
    """The paragraph's own text: .s with one character per letter, field or other thing, .at[i] = ("t", run),
    ("f", {"runs", "instr", "shown"}) or ("x", run)."""

    def __init__(self, p):
        self.s, self.at = "", []
        depth, cur = 0, None
        for r in p.iter(q("r"), q("fldSimple")):
            if next(r.iterancestors(q("p")), None) is not p:
                continue
            if r.tag == q("fldSimple"):
                if depth == 0:
                    self._add(FIELD, ("f", {"runs": [r], "instr": " ".join((r.get(q("instr")) or "").split()), "shown": _said(r)}))
                continue
            if next(r.iterancestors(q("fldSimple")), None) is not None:
                continue
            fc = r.find("w:fldChar", NS)
            kind = fc.get(q("fldCharType")) if fc is not None else None
            if kind == "begin":
                depth += 1
                if depth == 1:
                    cur = {"runs": [], "instr": "", "shown": "", "sep": False}
            if cur is not None:
                cur["runs"].append(r)
                if kind == "separate" and depth == 1:
                    cur["sep"] = True
                elif kind is None and not cur["sep"] and depth == 1:
                    cur["instr"] += "".join(i.text or "" for i in r.findall("w:instrText", NS))
                elif kind is None and cur["sep"]:
                    cur["shown"] += _said(r)
            elif kind is None:
                for ch in r:
                    if ch.tag == q("t"):
                        for c in ch.text or "":
                            self._add(c, ("t", r))
                    elif ch.tag == q("tab"):
                        self._add("\t", ("t", r))
                    elif ch.tag == q("noBreakHyphen"):
                        self._add("-", ("t", r))
                    elif ch.tag not in (q("rPr"), q("lastRenderedPageBreak")):
                        self._add(OTHER, ("x", r))
            if kind == "end":
                depth -= 1
                if depth == 0 and cur is not None:
                    cur["instr"] = " ".join(cur["instr"].split())
                    self._add(FIELD, ("f", cur)); cur = None

    def _add(self, c, at):
        self.s += c; self.at.append(at)

    def field(self, i):
        return self.at[i][1] if 0 <= i < len(self.at) and self.at[i][0] == "f" else None

    def word(self, i):
        f = self.field(i)
        return f["instr"].split(" ")[0].upper() if f and f["instr"] else ""


def _said(el):
    return "".join("\t" if e.tag == q("tab") else (e.text or "") for e in el.iter(q("t"), q("tab")))


def _run(like, text):
    r = etree.Element(q("r"))
    pr = like.find("w:rPr", NS) if like is not None else None
    if pr is not None:
        r.append(copy.deepcopy(pr))
    for bit in re.split(r"(\t)", text):
        if bit == "\t":
            etree.SubElement(r, q("tab"))
        elif bit:
            t = etree.SubElement(r, q("t")); t.text = bit; t.set(XML_SPACE, "preserve")
    return r


def _first_run(f):
    return next((x for x in f["runs"][0].iter(q("r"))), None) if f else None


def _cut(tx, a, b):
    """Takes characters a to b out of the paragraph; what is left of a run on either side stays in it. Returns
    (marker where a was, marker where b was): two empty elements to put new runs before, then take out."""
    whole = {}
    for i, (k, r) in enumerate(tx.at):
        if k == "t":
            whole.setdefault(id(r), (r, []))[1].append(i)
    marks = []
    for at, side in ((a, "first"), (b, "last")):
        m = etree.Element(q("proofErr"))
        near = tx.at[at] if side == "first" else tx.at[at - 1]
        el = (near[1]["runs"][0] if side == "first" else near[1]["runs"][-1]) if near[0] == "f" else near[1]
        (el.addprevious if side == "first" else el.addnext)(m)
        marks.append(m)
    for r, idx in whole.values():
        if not any(a <= i < b for i in idx) or any(tx.at[i][0] != "t" for i in idx):
            continue
        before, after = "".join(tx.s[i] for i in idx if i < a), "".join(tx.s[i] for i in idx if i >= b)
        if before:
            marks[0].addprevious(_run(r, before))
        if after:
            marks[1].addnext(_run(r, after))
        r.getparent().remove(r)
    for i in range(a, b):
        f = tx.field(i)
        for r in (f["runs"] if f else []):
            if r.getparent() is not None:
                r.getparent().remove(r)
    return marks


# ------------------------------------------------------------------ captions
def _rule_for(rules, label, ident="", chap=""):
    """The caption rule a number belongs to: by its SEQ name, else the appendix rule for an appendix chapter, else the body's."""
    hit = next((r for r in rules if ident and str(r.get("identifier")).casefold() == ident.casefold()), None)
    if hit is not None:
        return hit
    mine = [r for r in rules if str(r.get("label")).casefold() == label.casefold()]
    part = "appendix" if re.search(r"STYLEREF 7\b", chap) or re.fullmatch(r"[A-Z]", chap) else "body"
    return next((r for r in mine if r.get("part") == part), mine[0] if mine else None)


def fix_caption(p, rules, is_caption=False):
    """One paragraph to its caption rule. is_caption: it is in a caption style, so a typed number counts as one."""
    rules = [r for r in rules or [] if r.get("label") and r.get("identifier")]
    if not rules:
        return ""
    tx = _Text(p)
    idents = {str(r["identifier"]).casefold() for r in rules}
    labels = "|".join(sorted({re.escape(str(r["label"])) for r in rules}, key=len, reverse=True))
    at = next((i for i in range(len(tx.s)) if tx.word(i) == "SEQ" and
               (is_caption or (tx.field(i)["instr"].split() + ["", ""])[1].casefold() in idents)), None)
    chap_f = num_f = None
    if at is not None:
        m = re.search(rf"\b({labels})({BREAKS}*)(?:({FIELD}|[A-Z]|\d{{1,3}})?([.\-\u2013\u2014:\u2011]?)){BREAKS}*$", tx.s[:at], re.I)
        if not m or (m.group(3) == FIELD and tx.word(m.start(3)) != "STYLEREF"):
            return "no label"
        num_f, start, end = tx.field(at), m.end(1), at + 1
        chap_f = tx.field(m.start(3)) if m.group(3) == FIELD else None
        chap, num = (chap_f["shown"] if chap_f else m.group(3) or ""), num_f["shown"]
        ident = (num_f["instr"].split() + ["", ""])[1]
    else:
        m = re.match(rf"{BREAKS}*({labels})({BREAKS}+)(?:([A-Z]|\d{{1,3}})([.\-\u2013\u2014\u2011]))?(\d{{1,3}})(?=[.:\s\u00a0]|$)", tx.s, re.I) if is_caption else None
        if not m:
            return ""
        start, end, chap, num, ident = m.end(1), m.end(5), m.group(3) or "", m.group(5), ""
    rule = _rule_for(rules, m.group(1), ident, chap_f["instr"] if chap_f else chap)
    if rule is None:
        return "no label"
    chap_i, seq_i = caption_instrs(rule)
    sep, after = rule.get("separator", "-") if chap_i else "", AFTER.get(rule.get("after_number") or "period_tab", ". ")
    chap = chap or ("A" if rule.get("chapter_level") == 7 else "1")
    num = num or "1"
    tail = re.match(r"[ \u00a0]*[.:]?[ \u00a0\t]*", tx.s[end:]).end()
    if num_f is not None and num_f["runs"][0].tag == q("r") and num_f["instr"] == seq_i and tx.s[end:end + tail] == after:
        now = tx.s[start:end]                          # already as the rule has it?
        if (not chap_i and re.fullmatch(rf"{BREAKS}{FIELD}", now)) or (
                chap_i and chap_f is not None and chap_f["instr"] == chap_i and re.fullmatch(rf"{BREAKS}{FIELD}{re.escape(sep)}{FIELD}", now)):
            return ""
    like = _first_run(num_f) if num_f else tx.at[m.start(5)][1]
    # the number is written where it was, and what follows it just before the words, so a bookmark round the number stays round it
    if tail and end + tail <= len(tx.s):
        a, b = _cut(tx, end, end + tail)
        b.addprevious(_run(like, after))
        for x in (a, b):
            x.getparent().remove(x)
        tx = _Text(p)
        after = ""
    a, b = _cut(tx, start, end)
    new = [_run(like, " ")] + (_field_runs(like, chap_i, chap) + ([_run(like, sep)] if sep else []) if chap_i else []) + _field_runs(like, seq_i, num)
    if after:
        new.append(_run(like, after))
    for el in new:
        b.addprevious(el)
    for x in (a, b):
        x.getparent().remove(x)
    return "fixed"


# ------------------------------------------------------------------ page numbers
def fix_page_fields(p):
    """PAGE without a format of its own and without a chapter field in front of it (Word shows the chapter itself when the
    section numbers by chapter). Returns how many were changed."""
    n = 0
    for f in p.iter(q("fldSimple")):
        ins = " ".join((f.get(q("instr")) or "").split())
        if ins.split(" ")[0].upper() == "PAGE" and ins.upper() != "PAGE":
            f.set(q("instr"), " PAGE "); n += 1
    tx = _Text(p)
    for i in range(len(tx.s)):
        f = tx.field(i)
        if tx.word(i) != "PAGE" or f["runs"][0].tag != q("r") or f["instr"].upper() == "PAGE":
            continue
        its = [x for r in f["runs"] for x in r.findall("w:instrText", NS)]
        its[0].text = " PAGE "; its[0].set(XML_SPACE, "preserve")
        for x in its[1:]:
            x.text = ""
        n += 1
    while True:
        tx = _Text(p)
        hit = next((m for m in re.finditer(rf"{FIELD}[.\-\u2013\u2014\u2011]({FIELD})", tx.s) if tx.word(m.start(1)) == "PAGE"
                    and re.match(r"STYLEREF (\d|\"?heading \d)", tx.field(m.start())["instr"], re.I)), None)
        if hit is None:
            return n
        for x in _cut(tx, hit.start(), hit.start(1)):
            x.getparent().remove(x)
        n += 1


def _body_numbers(std):
    part = next((x for x in ((std or {}).get("pagination") or {}).get("parts") or [] if x.get("key") == "body"), None) or {}
    n = part.get("numbers")
    if not n:
        return None
    out = {"fmt": n["fmt"]} if n.get("fmt") and n["fmt"] != "decimal" else {}
    if n.get("chapter_level"):
        out["chapStyle"] = str(n["chapter_level"])
        if n.get("separator", "hyphen") != "hyphen":
            out["chapSep"] = n["separator"]
    return out


def fix_section(sect, want):
    """A page setup inside a part (a foldout page): the body's page number format; it never restarts the count."""
    el = sect.find("w:pgNumType", NS)
    now = {k: el.get(q(k)) for k in ("fmt", "start", "chapStyle", "chapSep") if el is not None and el.get(q(k)) is not None}
    if now.get("fmt") == "decimal":
        now.pop("fmt")
    if want is None or now == want:
        return False
    if el is not None:
        sect.remove(el)
    if want:
        el = etree.Element(q("pgNumType"))
        for k, v in want.items():
            el.set(q(k), v)
        insert_ordered(sect, el)
    return True


# ------------------------------------------------------------------ every part
def _names(root):
    out = {}
    for s in root.findall("w:style", NS):
        nm = s.find("w:name", NS)
        out[s.get(q("styleId"))] = nm.get(q("val")) if nm is not None else s.get(q("styleId"))
    return out


def _caption_styles(rules):
    """The caption styles by name; a rule with no style of its own names none."""
    return {"caption"} | {str(r["style"]).casefold() for r in rules if r.get("style")}


def _in_caption(p, names, styles):
    ps = p.find("w:pPr/w:pStyle", NS)
    return ps is not None and str(names.get(ps.get(q("val")), "")).casefold() in styles


def _part_name(dp):
    nm = dp.find("w:docPartPr/w:name", NS)
    return nm.get(q("val")) if nm is not None else "(no name)"


def write(pkg, std):
    """Every Quick Part of the open package. Returns {"captions", "pages", "left": [(part, why)]}."""
    g = G.gloss_part(pkg)
    out = {"captions": 0, "pages": 0, "left": []}
    if not g:
        return out
    pkg.touch(g)
    rules = std.get("captions") or []
    names, styles = _names(pkg.tree(pkg.word_part("/styles"))), _caption_styles(rules)
    want = _body_numbers(std)
    for dp in pkg.tree(g).iter(q("docPart")):
        pkg.mark(dp)
        for p in dp.iter(q("p")):
            said = fix_caption(p, rules, _in_caption(p, names, styles))
            out["captions"] += said == "fixed"
            if said and said != "fixed":
                out["left"].append((_part_name(dp), "its caption has a number but no label"))
            out["pages"] += fix_page_fields(p)
        for sect in dp.iter(q("sectPr")):
            out["pages"] += bool(fix_section(sect, want))
    for (typ, t, mode) in pkg.rels_of(g).values():
        if mode != "External" and typ.endswith(("/header", "/footer")) and pkg.has(t):
            pkg.touch(t)
            for p in pkg.tree(t).iter(q("p")):
                pkg.mark(p)
                out["pages"] += fix_page_fields(p)
    return out


def misfits(path, std):
    """[(Quick Part, why it does not fit the template it is in)], in the order Word's file has them."""
    pkg = Package(path)
    g, sp = G.gloss_part(pkg), pkg.word_part("/styles")
    if not g or not sp:
        return []
    names = _names(pkg.tree(sp))
    twice = {n for n in (x.casefold() for x in names.values()) if sum(1 for y in names.values() if y.casefold() == n) > 1}
    rules = (std or {}).get("captions") or []
    styles = _caption_styles(rules)
    out = []
    for dp in pkg.tree(g).iter(q("docPart")):
        name, dp = _part_name(dp), copy.deepcopy(dp)
        refs = [e.get(q("val")) for e in dp.iter(*G.STYLE_REFS)]
        lost = sorted({r for r in refs if r not in names})
        if lost:
            out.append((name, "it uses styles the template does not have: " + ", ".join(lost)))
        two = sorted({names[r] for r in refs if r in names and names[r].casefold() in twice})
        if two:
            out.append((name, "the template has two styles of one name: " + ", ".join(two)))
        said = {fix_caption(p, rules, _in_caption(p, names, styles)) for p in dp.iter(q("p"))}
        if "fixed" in said:
            out.append((name, "its caption is not numbered as Formatting says"))
        if "no label" in said:
            out.append((name, "its caption has a number but no label"))
        if sum(fix_page_fields(p) for p in dp.iter(q("p"))):
            out.append((name, "its page number has a format of its own"))
    return out
