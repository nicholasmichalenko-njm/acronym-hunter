"""The field check in Copy Review, kind Field codes (4.346.0, RF-5 of open item 270; the design is
claude/stationkeeper-cross-references-direction.md, "References that hold, ranges, and fields by what they do", point 8).
It reports and never fixes; each finding is a comment in the edited copy.

  field_style     STYLEREF, or a table of contents' own list, names a style the draft does not have
  field_missing   a bookmark, document property or document variable that is not in the draft
  field_outside   LINK, INCLUDETEXT, INCLUDEPICTURE, DDE, RD, DATABASE, a linked picture or object, a link to a file
  field_date      DATE or TIME, which changes each time the file opens (a locked one does not)
  field_name      FILENAME or TEMPLATE, which shows a file's name or path
  field_error     any other field that shows an error

Read: the body with its tables and text boxes, headers, footers, footnotes and endnotes. One finding per field, the reason
before the error it shows. A reference in the body is Cross-references' own (xrefreview.py) and is not listed here.
findings(path, on) -> Copy Review findings. No Qt; nothing leaves the PC."""
import re

from lxml import etree
from prodengine.engine.pkg import Package, NS
from prodengine.engine.ordered import q

GROUP = "Field codes"
STYLE, MISSING, OUTSIDE, DATE, NAME, ERROR = ("field_style", "field_missing", "field_outside", "field_date", "field_name", "field_error")
# (id, what Copy Review calls it, level, example)
RULES = ((STYLE, "A field that names a style the draft does not have", "Fix", 'STYLEREF "Old Title"'),
         (MISSING, "A field whose bookmark or document property is not there", "Fix", 'DOCPROPERTY "Contract Number"'),
         (OUTSIDE, "A link to an outside file", "Check", "a table linked to a workbook"),
         (DATE, "A date that changes each time the file opens", "Check", "DATE on the cover"),
         (NAME, "A file name or path the customer would see", "Check", "FILENAME in the footer"),
         (ERROR, "A field that shows an error", "Fix", "Error! No text of specified style in document."))
SAYS = {STYLE: "Every field that names a style names one the document has.",
        MISSING: "Every bookmark and document property a field reads is in the document.",
        OUTSIDE: "No field, picture or link reads a file outside the document.",
        DATE: "No date or time changes by itself when the file opens.",
        NAME: "No field shows a file's name or path.",
        ERROR: "No field shows an error."}
_FIX = {STYLE: "Edit the field in Word and pick a style the draft has", MISSING: "Point it at one that is there, or take the field out",
        OUTSIDE: "Break the link in Word, so the draft holds its own copy", DATE: "Type the date, or lock the field",
        NAME: "Take the field out", ERROR: "Correct the field in Word, then update it"}
_READS = {"LINK", "INCLUDETEXT", "INCLUDE", "INCLUDEPICTURE", "IMPORT", "DDE", "DDEAUTO", "RD", "DATABASE"}
_REFS = {"REF", "PAGEREF", "NOTEREF"}
_ERR = re.compile(r"Error!\s*[^.!]*\.?|!(?:Syntax Error|Undefined Bookmark|Unexpected End of Formula|Zero Divide|Missing Operator)[^.]*\.?")
_WEB = re.compile(r"(?!file:)[a-z][a-z0-9+.\-]+:|www\.|#", re.I)              # two letters or more: C: is a drive
_TOKEN = re.compile(r'"([^"]*)"|(\\\S)|([^\s"\\]\S*)')
# Every Word file has these, filled in or not (Word's own list of properties)
_BUILT_IN = {x.casefold() for x in ("Title", "Subject", "Author", "Keywords", "Comments", "Template", "LastSavedBy", "LastAuthor", "RevisionNumber", "Revision",
             "NameofApplication", "LastPrinted", "CreateTime", "LastSavedTime", "TotalEditingTime", "Pages", "Words", "Characters", "Security", "Category",
             "Format", "Manager", "Company", "Bytes", "Lines", "Paragraphs", "Slides", "Notes", "HiddenSlides", "MMClips", "HyperlinkBase",
             "CharactersWithSpaces", "ContentType", "ContentStatus", "Language", "DocumentVersion")}
_MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_PIC, _OLE = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip", "{urn:schemas-microsoft-com:office:office}OLEObject"


class _Field:
    """One field as it is read: its own code (another field inside it left out), what it shows, and where."""
    def __init__(self, para, start, code="", locked=False, dead=False):
        self.para, self.start, self.end, self.code, self.locked, self.dead = para, start, start, code, locked, dead
        self.shown, self.sep, self.mixed, self.said = [], bool(code), False, False

    @property
    def kind(self):
        return (self.code.split() or [""])[0].upper()


def _tokens(code):
    """[(text, is a switch)] after the field's own name; a doubled backslash in a path reads as one."""
    code = code.replace("\u201c", '"').replace("\u201d", '"')
    got = [((m.group(1) if m.group(1) is not None else m.group(2) or m.group(3)).replace("\\\\", "\\"), m.group(2) is not None)
           for m in _TOKEN.finditer(code)]
    return got[1:]


def _after(toks, switch):
    """The word after a switch, "" when it is not there."""
    for k, (t, sw) in enumerate(toks[:-1]):
        if sw and t.lower() == switch and not toks[k + 1][1]:
            return toks[k + 1][0]
    return ""


def _name(toks):
    """The first words before any switch: a name with spaces and no quotation marks is one name."""
    out = []
    for t, sw in toks:
        if sw:
            break
        out.append(t)
    return out


class _Doc:
    """What the draft has: style names, bookmarks, properties and variables, in lower case."""
    def __init__(self, pkg):
        self.styles, self.marks, self.props, self.vars = set(), {"_top"}, set(_BUILT_IN), set()
        sp = pkg.word_part("/styles")
        for s in pkg.tree(sp).findall("w:style", NS) if sp else ():
            for tag in ("w:name", "w:aliases"):
                el = s.find(tag, NS)
                self.styles |= {x.strip().casefold() for x in (el.get(q("val")) or "").split(",")} if el is not None else set()
        for part in parts(pkg):
            self.marks |= {(b.get(q("name")) or "").casefold() for b in pkg.tree(part[0]).iter(q("bookmarkStart"))}
        for _t, target, mode in pkg.rels_of("").values():
            if target.endswith("custom.xml") and mode != "External" and target in pkg.raw:
                self.props |= {(p.get("name") or "").casefold() for p in pkg.tree(target)}
        st = pkg.word_part("/settings")
        if st:
            self.vars = {(v.get(q("name")) or "").casefold() for v in pkg.tree(st).iter(q("docVar"))}


def parts(pkg):
    """[(part, where)]: the body first ("" for where), then headers, footers and notes."""
    out = [(pkg.main, "")]
    for suffix, where in (("/header", "Header"), ("/footer", "Footer"), ("/footnotes", "Footnotes"), ("/endnotes", "Endnotes")):
        out += [(p, where) for p in pkg.related(pkg.main, suffix) if p in pkg.raw]
    return out


def _file(target):
    """The outside file a link opens, "" for a web or mail address or none."""
    return "" if not target or _WEB.match(target) else target


def _judge(f, doc, body, inside, on):
    """(rule, why) for one field, None when it is fine or another check lists it. inside: it stands in another field."""
    kind, toks = f.kind, _tokens(f.code)
    names = _name(toks)
    if body and not inside and (kind in _REFS or kind == "HYPERLINK" and not names and _after(toks, "\\l")):
        return None                                      # Cross-references lists it
    got = []
    if not f.mixed:                                      # its name comes from another field: nothing to compare
        if kind == "STYLEREF" and names and not names[0].isdigit() and not {names[0].casefold(), " ".join(names).casefold()} & doc.styles:
            got.append((STYLE, f"It takes its words from the style {names[0]}, which is not in the draft."))
        if kind == "TOC":
            listed = [x.strip() for x in re.split(r"[,;]", _after(toks, "\\t"))]
            gone = [x for x in listed if x and not x.isdigit() and x.casefold() not in doc.styles]
            if gone:
                got.append((STYLE, f"The table of contents lists the style {', '.join(gone)}, which is not in the draft."))
        mark = (names[0] if names and kind in _REFS else _after(toks, "\\b") if kind == "TOC" else
                _after(toks, "\\l") if kind == "HYPERLINK" and not names else "")
        if mark and mark.casefold() not in doc.marks:
            got.append((MISSING, f"It points to the bookmark {mark}, which is not in the draft."))
        if kind == "DOCPROPERTY" and names and not {names[0].casefold(), " ".join(names).casefold()} & doc.props:
            got.append((MISSING, f"It shows the document property {names[0]}, which the draft does not have."))
        if kind == "DOCVARIABLE" and names and names[0].casefold() not in doc.vars:
            got.append((MISSING, f"It shows the document variable {names[0]}, which the draft does not have."))
    if kind in _READS:
        at = names[1] if kind in ("LINK", "DDE", "DDEAUTO") and len(names) > 1 else names[0] if names else _after(toks, "\\d")
        got.append((OUTSIDE, f"It reads {at or 'another file'}. The customer does not have that file, and updating the field can fail or change it."))
    if kind == "HYPERLINK" and names and _file(names[0]):
        got.append((OUTSIDE, f"It opens {names[0]}. The customer does not have that file."))
    if kind in ("DATE", "TIME") and not f.locked:
        got.append((DATE, "Word puts today's date here each time the file opens or prints." if kind == "DATE" else
                    "Word puts the time of day here each time the file opens or prints."))
    if kind in ("FILENAME", "TEMPLATE"):
        what = "path" if any(sw and t.lower() == "\\p" for t, sw in toks) else "name"
        got.append((NAME, f"It shows the {'template' if kind == 'TEMPLATE' else 'file'}'s {what}, as saved on your side."))
    err = _ERR.search("".join(f.shown))
    if err and not f.said:
        got.append((ERROR, "Word could not work it out."))
    got = next((x for x in got if on(x[0])), None)
    return got and (got[0], got[1] + (f" It shows: {err.group(0).strip()}" if err else ""))


def _walk(root, rels, doc, body, on):
    """[(rule, why, paragraph element, start, end, what it shows, its code)] for one part, in order."""
    out, open_, pos, skip = [], [], {}, 0                  # skip: inside Word's second copy of a text box, or a deletion

    def close(f):
        for up in open_:
            up.mixed = up.mixed or not up.sep
        if f.dead or any(x.dead or x.kind == "TOC" for x in open_):
            return                                       # a table of contents' lines are its own; it shows their errors
        got = _judge(f, doc, body, bool(open_), on)
        if got:
            for up in open_:
                up.said = True
            out.append((*got, f.para, f.start, f.end, "".join(f.shown), " ".join(f.code.split())))

    def add(rule, why, el, shown, code):
        p = next(el.iterancestors(q("p")), None)
        if p is not None and not skip and on(rule) and not any(x.kind in _READS | {"TOC"} for x in open_):
            out.append((rule, why, p, pos.get(p, 0), pos.get(p, 0) + len(shown), shown, code))

    for ev, el in etree.iterwalk(root, events=("start", "end")):
        tag = el.tag
        if tag in (_MC + "Fallback", q("del"), q("moveFrom")):
            skip += 1 if ev == "start" else -1
        elif ev == "end":
            if tag == q("fldSimple") and open_:
                f = open_.pop()
                f.end = pos.get(f.para, f.start)
                close(f)
        elif tag == q("t"):
            s = el.text or ""
            for p in el.iterancestors(q("p")):
                pos[p] = pos.get(p, 0) + len(s)
            if not skip:
                for f in open_:
                    if f.sep:
                        f.shown.append(s)
        elif tag == q("instrText") and open_ and not open_[-1].sep:
            open_[-1].code += el.text or ""
        elif tag == q("fldSimple") or tag == q("fldChar") and el.get(q("fldCharType")) == "begin":
            p = next(el.iterancestors(q("p")), None)
            open_.append(_Field(p, pos.get(p, 0), el.get(q("instr")) or "", el.get(q("fldLock")) in ("1", "true", "on"), bool(skip) or p is None))
        elif tag == q("fldChar") and open_:
            f = open_[-1]
            if el.get(q("fldCharType")) == "separate":
                f.sep, f.start = True, pos.get(f.para, 0)
            else:
                open_.pop()
                f.end = pos.get(f.para, f.start)
                close(f)
        elif tag == q("hyperlink"):
            typ_target = rels.get(el.get(_R + "id")) or ("", "", None)
            shown, at, mark = "".join(t.text or "" for t in el.iter(q("t"))), _file(typ_target[1]) if typ_target[2] == "External" else "", el.get(q("anchor")) or ""
            if at:
                add(OUTSIDE, f"It opens {at}. The customer does not have that file.", el, shown, f'HYPERLINK "{at}"')
            elif mark and not typ_target[1] and mark.casefold() not in doc.marks:
                add(MISSING, f"It points to the bookmark {mark}, which is not in the draft.", el, shown, f'HYPERLINK \\l "{mark}"')
        elif tag in (_PIC, _OLE):
            at = rels.get(el.get(_R + ("link" if tag == _PIC else "id")))
            if at and at[2] == "External" and (tag == _PIC or el.get("Type") == "Link"):
                add(OUTSIDE, f"The {'picture' if tag == _PIC else 'object'} is linked to {at[1]}. The customer does not have that file.", el, "", "")
    return out


def findings(path, on=lambda _rule: True):
    """One finding per field with something to say, in the draft's order; the same field in several headers is one. One outside
    the body stands on the draft's first words, since Copy Review reads the body, and says where it is."""
    import techedit as T
    pkg = Package(path)
    doc, titles = _Doc(pkg), {r: (t, lv) for r, t, lv, _e in RULES}
    paras = list(pkg.tree(pkg.main).find("w:body", NS).iter(q("p")))
    where = {p: i for i, p in enumerate(pkg.tree(pkg.main).iter(q("p")))}
    text = {p: "".join(t.text or "" for t in p.iter(q("t"))) for p in paras}
    first = next((where[p] for p in paras if text[p].strip()), 0)
    head, sec = "", {}
    names = {s.get(q("styleId")): (s.find("w:name", NS).get(q("val")) or "") for s in (pkg.tree(pkg.word_part("/styles")).findall("w:style", NS)
             if pkg.word_part("/styles") else ()) if s.find("w:name", NS) is not None}
    for p in paras:
        st = p.find("w:pPr/w:pStyle", NS)
        if st is not None and names.get(st.get(q("val")), "").lower().startswith("heading") and text[p].strip():
            head = text[p].strip()
        sec[p] = head
    out, away = [], {}
    for part, place in parts(pkg):
        for rule, why, p, a, b, shown, code in _walk(pkg.tree(part), pkg.rels_of(part), doc, not place, on):
            hit = " ".join(shown.split())[:120] or (f"{{ {code} }}" if code else "")
            line = text[p] if p in text else "".join(t.text or "" for t in p.iter(q("t")))
            f = {"rule": rule, "title": titles[rule][0], "group": GROUP, "level": titles[rule][1], "hit": hit, "fix": _FIX[rule],
                 "why": why + (f" Its code is {{ {code} }}." if code else "")}
            if place:
                seen = away.setdefault((rule, place, code or hit), [f, 0])
                seen[1] += 1
                if seen[1] > 1:
                    continue
                f.update(para=first, start=0, end=0, section=place, sentence=" ".join(line.split()), key=f"{rule}|{place}|{code or hit}")
            else:
                f.update(para=where[p], start=a, end=a, section=sec.get(p, ""), sentence=T._sentence_at(line, a), key=f"{rule}|{where[p]}|{a}|{hit}")
            out.append(f)
    for (_rule, place, _c), (f, n) in away.items():
        note = place.endswith("notes")
        f["why"] = (f"In {n} {place.lower()}s. " if n > 1 and not note else f"In the {place.lower()}{f', {n} times' if n > 1 else ''}. ") + f["why"]
    return out
