"""A redline made in the app, written to Word (4.354.0, RL-A, open item 275; claude/stationkeeper-redlining-in-the-app-
direction-2026-11-25.md, "The first release", points 5 and the rules).

tracked(base, marks, out)  real Word insertions, deletions and comments, each under the name of the person who made it
plain(base, marks, out)    removed words red and struck, added words red (no underline), with no names, no comments and
                           nothing to accept: the copy to send
base is the document's Word copy (or the customer's own Word file); it is only read. Both start from its clean form
(redlinedoc), so redlines it came with are written from marks like any other. Both read the file they wrote and list every
difference: ours undone must give the customer's words, ours taken must give the page's (check).
A mark: {"kind": Strike, Insert, Replace or Comment, "para", "s", "e", "words", "new", "note", "author", "date"}; a comment may
also have "end" (paragraph, place), where it goes on past its own, and "done".
Rules only (No AI); nothing leaves the PC; no Qt."""
import datetime, difflib, os, re, zipfile

from lxml import etree

import redlinedoc as RD
import redlinelabels as RL
import redlinemarks as RM
from prodengine.engine.ordered import ensure, remove
from redlinemarks import W, XS

RED = "FF0000"
_CLIMB = {W + x for x in ("hyperlink", "fldSimple", "smartTag", "ins", "del", "customXml")}


class Para(RD.Para):
    """A paragraph while it is being redlined: its places count the customer's words only, so they hold however many
    redlines are already in it."""
    def atoms(self):
        pos, out = 0, []
        for el, r, _a, _b, t in super().atoms():
            if next(r.iterancestors(W + "ins"), None) is None:
                out.append((el, r, pos, pos + len(t), t))
                pos += len(t)
        return out

    def fields(self):
        """[[the runs of one field, from its begin to its end]] of the fields whole in this paragraph, outer ones last."""
        out, open_ = [], []
        for r in self.p.iter(W + "r"):
            if next(r.iterancestors(W + "p")) is not self.p:
                continue
            for f in open_:
                f.append(r)
            for c in r.iter(W + "fldChar"):
                k = c.get(W + "fldCharType")
                if k == "begin":
                    open_.append([r])
                elif k == "end" and open_:
                    out.append(open_.pop())
        return out


def _in(el, group):
    return any(el is x for x in group)


class Writer(RM.Writer):
    def delete(self, para, s, e, author, date):
        runs = para.runs(s, e, alone=True)
        for f in para.fields():                          # all of a field's words: the field goes, not only what it shows
            shown = [r for _el, r, _a, _b, _t in para.atoms() if _in(r, f)]
            if shown and all(_in(r, runs) for r in shown):
                runs = [r for r in para.p.iter(W + "r") if _in(r, runs) or _in(r, f)]
        last = None
        for r in runs:
            if next(r.iterancestors(W + "del"), None) is not None:
                continue
            if last is None or last.getnext() is not r:
                last = etree.Element(W + "del")
                last.set(W + "id", self.nid()); last.set(W + "author", author); last.set(W + "date", date)
                r.addprevious(last)
            last.append(r)
            for t in r.iter(W + "t", W + "instrText"):
                t.tag = W + ("delText" if t.tag == W + "t" else "delInstrText")
        return len(runs)

    def insert(self, para, off, text, author, date):
        para.split(off)
        at = para.atoms()
        left = next((r for _el, r, _a, b, _t in reversed(at) if b == off), None)
        right = next((r for _el, r, a, _b, _t in at if a == off), None)
        ins = etree.Element(W + "ins")
        ins.set(W + "id", self.nid()); ins.set(W + "author", author); ins.set(W + "date", date)
        run = etree.SubElement(ins, W + "r")
        t = etree.SubElement(run, W + "t"); t.text = text; t.set(XS, "preserve")
        if left is None:
            ppr = para.p.find(W + "pPr")
            para.p.insert(0 if ppr is None else 1, ins)
            like = right
        else:
            spot, out = left, False
            for f in para.fields():                      # after the whole field, not inside what it shows
                if _in(spot, f) and not (right is not None and _in(right, f)):
                    spot, out = f[-1], True
            while spot.getparent() is not para.p:
                up = spot.getparent()
                if right is not None and _in(up, list(right.iterancestors())) and up.tag not in (W + "del", W + "ins"):
                    break
                if up.tag not in _CLIMB and up.tag not in (W + "sdt", W + "sdtContent"):
                    break
                out = out or up.tag in (W + "hyperlink", W + "fldSimple")
                spot = up
            while spot.getnext() is not None and spot.getnext().tag == W + "ins":
                spot = spot.getnext()                    # two inserts at one place keep their order
            spot.addnext(ins)
            like = (right if right is not None else None) if out else left
        rpr = like.find(W + "rPr") if like is not None and like.tag == W + "r" else None
        if rpr is not None:
            rpr = RD._copy(rpr)
            if left is not right and right is not None and right.find(f"{W}rPr/{W}vertAlign") is None:
                remove(rpr, "vertAlign")
            run.insert(0, rpr)
        return ins

    def comment(self, start, end, author, date, text, parent=None):
        (para, s), (last, e) = start, end
        cid = self.nid()
        runs = para.runs(s, e) if last is para and e > s else [] if last is para else para.runs(s, len(para.text())) + last.runs(0, e)
        rs, re_ = etree.Element(W + "commentRangeStart"), etree.Element(W + "commentRangeEnd")
        rs.set(W + "id", cid); re_.set(W + "id", cid)
        ref = etree.Element(W + "r")
        etree.SubElement(etree.SubElement(ref, W + "rPr"), W + "rStyle").set(W + "val", "CommentReference")
        etree.SubElement(ref, W + "commentReference").set(W + "id", cid)
        if runs:
            self._out_of(runs[0]).addprevious(rs); self._out_of(runs[-1]).addnext(re_)
        else:
            para.split(s)
            left = next((r for _el, r, _a, b, _t in reversed(para.atoms()) if b == s), None)
            if left is not None:
                self._out_of(left).addnext(rs)
            else:
                para.p.insert(0 if para.p.find(W + "pPr") is None else 1, rs)
            rs.addnext(re_)
        re_.addnext(ref)
        self.comments.append([cid, author, date, text, None, False])
        return cid

    @staticmethod
    def _out_of(el):
        while el.getparent() is not None and el.getparent().tag in _CLIMB:
            el = el.getparent()
        return el


# ------------------------------------------------------------------ the words with the redlines taken
def _changes(marks):
    return [m for m in marks if m["kind"] != "Comment"]


def _fits(texts, m):
    return 0 <= m["para"] < len(texts) and 0 <= m["s"] <= m["e"] <= len(texts[m["para"]]) and texts[m["para"]][m["s"]:m["e"]] == m["words"]


def taken(texts, marks):
    """The paragraphs' words with every change taken."""
    out = []
    for n, t in enumerate(texts):
        mine = [(i, m) for i, m in enumerate(marks) if m["para"] == n and m["kind"] != "Comment"]
        for _i, m in sorted(mine, key=lambda x: (x[1]["s"], x[1]["e"], x[0]), reverse=True):
            t = t[:m["s"]] + m["new"] + t[m["e"]:]
        out.append(t)
    return out


def gap(text, m):
    """The space a Replace needs between the struck words and the new ones in the red text copy, so they do not run
    together. None inside a word."""
    if m["kind"] != "Replace" or not m["new"] or m["new"][0].isspace() or m["words"][-1:].isspace():
        return ""
    inside = m["s"] > 0 and text[m["s"] - 1].isalnum() and m["words"][:1].isalnum()
    return "" if inside else " "


def _stamp(m):
    d = str(m.get("date") or "")
    got = re.match(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d)(:\d\d)?", d)
    return f"{got.group(1)}T{got.group(2)}{got.group(3) or ':00'}Z" if got else datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")


def _apply(doc, marks, space=False, notes=True):
    """The marks written into a Doc as tracked changes and comments. Returns (writer, the marks it could not place)."""
    texts = [P.text() for P in doc.paras]
    wr = Writer(doc.root)
    good = [m for m in marks if _fits(texts, m)]
    paras = {}
    for m in good:
        paras.setdefault(m["para"], Para(doc.paras[m["para"]].p))
    by = lambda m: ("Reviewer" if not m.get("author") else m["author"], _stamp(m))   # noqa: E731
    for m in good:                                     # comments first: they only stand beside the words
        if m["kind"] == "Comment" and notes:
            last = m.get("end") or (m["para"], m["e"])     # 4.359.0: a comment over several paragraphs is one
            wr.comment((paras[m["para"]], m["s"]), (paras.setdefault(last[0], Para(doc.paras[last[0]].p)), last[1]), *by(m), m["note"])
            wr.comments[-1][5] = bool(m.get("done"))
    for m in good:
        if m["kind"] in ("Strike", "Replace"):
            wr.delete(paras[m["para"]], m["s"], m["e"], *by(m))
    for m in good:
        if m["kind"] in ("Insert", "Replace") and m["new"]:
            wr.insert(paras[m["para"]], m["e"], (gap(texts[m["para"]], m) if space else "") + m["new"], *by(m))
    return wr, [m for m in marks if m not in good]


def _save(doc, out):
    doc.data["word/document.xml"] = RD.dump(doc.root)
    tmp = out + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for n in doc.names:
            z.writestr(n, doc.data[n])
    os.replace(tmp, out)


def _result(out, kind, marks, lost, base, **more):
    done = [m for m in marks if m not in lost]
    return dict({"path": out, "kind": kind, "made": len(_changes(done)), "comments": sum(1 for m in done if m["kind"] == "Comment"),
                 "not_placed": lost}, **more)


def tracked(base, marks, out):
    doc = RD.Doc(base)
    wr, lost = _apply(doc, marks)
    if wr.comments:
        doc.data["word/comments.xml"], doc.data["word/commentsExtended.xml"] = wr.parts()
        if "word/_rels/document.xml.rels" not in doc.data:
            doc.data["word/_rels/document.xml.rels"] = f'<Relationships xmlns="{RM.RELS}"/>'.encode()
            doc.names.append("word/_rels/document.xml.rels")
        RM._package(doc.data, doc.names)
    _save(doc, out)
    return _result(out, "tracked", marks, lost, base, differences=check(base, [m for m in marks if m not in lost], out))


def _show(root, color):
    """Tracked changes turned into how they look: struck and colored, or colored."""
    for tag, struck in ((W + "del", True), (W + "ins", False)):
        for el in list(root.iter(tag)):
            for r in el.iter(W + "r"):
                rpr = r.find(W + "rPr")
                if rpr is None:
                    rpr = etree.Element(W + "rPr"); r.insert(0, rpr)
                remove(rpr, "color", "strike", "dstrike", *(() if struck else ("u",)))
                if struck:
                    ensure(rpr, "strike")
                else:
                    ensure(rpr, "strike", {"val": "0"}); ensure(rpr, "u", {"val": "none"})
                ensure(rpr, "color", {"val": color})
                for t in r.iter(W + "delText", W + "delInstrText"):
                    t.tag = W + ("t" if t.tag == W + "delText" else "instrText")
            RD._unwrap(el)


def _no_names(doc):
    """No person's name in the file's properties; the title and the rest stay."""
    for n in doc.names:
        if re.match(r"docProps/(core|app)\.xml$", n):
            root = etree.fromstring(doc.data[n])
            for el in root.iter():
                if isinstance(el.tag, str) and etree.QName(el).localname in ("creator", "lastModifiedBy", "Manager"):
                    el.text = None
            doc.data[n] = RD.dump(root)


def plain(base, marks, out, color=RED):
    doc = RD.Doc(base)
    changes = _changes(marks)
    _wr, lost = _apply(doc, changes, space=True, notes=False)
    _show(doc.root, color)
    _no_names(doc)
    _save(doc, out)
    left_out = len(marks) - len(changes)
    made = [m for m in changes if m not in lost]
    return _result(out, "plain", changes, lost, base, left_out=left_out, color=color,
                   differences=check(base, made, out, color), left=left(out, marks))


# ------------------------------------------------------------------ the checks, from the file as it was written
def _read(path):
    with zipfile.ZipFile(path) as z:
        root = etree.fromstring(z.read("word/document.xml"))
        styles = etree.fromstring(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else None
    return RD.paragraphs(root), RL.Look(styles)


def _under(r, tag):
    return next(r.iterancestors(W + tag), None) is not None


def _texts(path, side, color=None):
    """The paragraphs of a file with the redlines undone ("theirs") or taken ("ours"): tracked changes, or with color the
    runs in that color, struck or not."""
    els, look = _read(path)
    out = []
    for p in els:
        t = []
        for _el, r, _a, _b, s in RD.Para(p).atoms():
            if color is None:
                skip = _under(r, "ins") if side == "theirs" else _under(r, "del")
            else:
                c, struck = look.raw(p, r) if r.tag == W + "r" else (None, False)
                skip = (c or "").upper() == color.upper() and bool(struck) == (side == "ours")
            if not skip:
                t.append(s)
        out.append("".join(t))
    return out


def _differences(want, have, doc):
    out = []
    ops = difflib.SequenceMatcher(a=want, b=have, autojunk=False).get_opcodes() if want != have else []
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            continue
        for k in range(max(i2 - i1, j2 - j1)):
            a = want[i1 + k] if i1 + k < i2 else ""
            b = have[j1 + k] if j1 + k < j2 else ""
            wa, wb = a.split(), b.split()
            words = [x for x in difflib.SequenceMatcher(a=wa, b=wb, autojunk=False).get_opcodes() if x[0] != "equal"]
            n = min(i1 + k, len(want) - 1)
            place = doc.place(n) if n >= 0 else ""
            out += [{"place": place, "was": " ".join(wa[p:q]), "now": " ".join(wb[u:v])} for _t, p, q, u, v in words] or \
                   [{"place": place, "was": a, "now": b}]
    return out


def check(base, marks, out, color=None):
    """[{"place", "was", "now"}]: where the file written is not the customer's words with our redlines. Both ways: ours
    undone, and ours taken. With color the red text copy: the customer's own words in that color count alike in both."""
    doc = RD.Doc(base)
    clean = [P.text() for P in doc.paras]
    if color is None:
        undone, now = clean, taken(clean, marks)
    else:
        undone = _own(doc, color, "theirs", marks); now = _own(doc, color, "ours", [m for m in marks if m["kind"] != "Comment"])
    found = _differences(undone, _texts(out, "theirs", color), doc) + _differences(now, _texts(out, "ours", color), doc)
    seen, uniq = set(), []
    for x in found:
        k = tuple(x.values())
        if k not in seen:
            seen.add(k); uniq.append(x)
    return uniq


def _own(doc, color, side, marks=()):
    """The clean form as _texts will read it back from the red text copy: the customer's own words in our color are left
    out as ours would be, and (ours) each redline is in its place."""
    look = RL.Look(doc.styles)
    out = []
    for n, P in enumerate(doc.paras):
        keep, text = [], P.text()
        for _el, r, a, b, _t in P.atoms():
            c, struck = look.raw(P.p, r) if r.tag == W + "r" else (None, False)
            keep += [not ((c or "").upper() == color.upper() and bool(struck) == (side == "ours"))] * (b - a)
        mine = sorted(((i, m) for i, m in enumerate(marks) if m["para"] == n), key=lambda x: (x[1]["s"], x[1]["e"], x[0]))
        if side == "theirs":                           # words of theirs we struck are struck now, whatever their color was
            for _i, m in mine:
                keep[m["s"]:m["e"]] = [True] * (m["e"] - m["s"])
            mine = []
        t, at = [], 0
        for _i, m in mine:
            t += [c for c, k in zip(text[at:m["s"]], keep[at:m["s"]]) if k]
            t.append((gap(text, m) + m["new"]) if m["new"] else "")
            at = m["e"]
        t += [c for c, k in zip(text[at:], keep[at:]) if k]
        out.append("".join(t))
    return out


def left(path, marks=()):
    """What a copy to send still holds that it must not: tracked changes, comments, a person's name. [] when none."""
    out = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        story = " ".join(z.read(n).decode("utf-8", "replace") for n in names if RD._STORY.match(n))
        props = " ".join(z.read(n).decode("utf-8", "replace") for n in names if n.startswith("docProps/") and n.endswith(".xml"))
    if re.search(r"<w:(ins|del|moveFrom|moveTo)[ >]", story):
        out.append("tracked changes")
    if re.search(r"<w:comment(Reference|RangeStart)\b", story) or any(re.match(r"word/comments\w*\.xml$", n) for n in names):
        out.append("comments")
    who = re.findall(r"<(?:\w+:)?(?:creator|lastModifiedBy|Manager)(?: [^>]*)?>([^<]+)</", props)
    if any(w.strip() for w in who) or any(re.match(r"word/people\.xml$", n) for n in names):
        out.append("a person's name")
    return out


def out_name(source, kind, when=None, ext=".docx"):
    """A dated name for an export, never one Prepare gives its own copies."""
    stem = os.path.splitext(os.path.basename(source))[0]
    words = {"plain": "redlined", "tracked": "redlined, tracked changes"}[kind]
    return f"{stem} - {words} - {(when or datetime.date.today()).isoformat()}{ext}"
