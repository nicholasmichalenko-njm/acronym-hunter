"""Which section of our outline a heading in Word is (HT-2 of open item 274; claude/stationkeeper-hidden-tags-direction.md).
Make the Setup puts one hidden bookmark on every heading: _SK and the outline heading's own ID (outlinelive), never its words.
Authors see nothing, and the tag stays on the heading when it is reworded, renumbered or moved. The words are remembered too, in
document variables named SK Sections, as the cross-references are (refmemory), so a lost tag can be put back by Update Field
Codes in Word.

  put(xml, oid)      a section's Word content with the tag on its heading ("" as it came when it has none)
  ids_now(M)         every heading has its ID before a setup is made
  finish(path, entries)  after a setup is written: each tag's own number in the file, and the memory. entries: its outline's
  on(root, words)    {paragraph: oid}: the heading each tag is on, and {paragraph: [oid]}: the places of a tag that covers several,
                     none with its words. That one is not guessed. words: what the document remembers (kept)
  kept(path)         {oid: words}: what the document remembers
  strip(root)        takes the memory out of word/settings.xml (the tags themselves go with sktags)
The tag covers the heading and its paragraph mark. Tried in Word on 2026-12-25: on the words alone it is lost when they are typed
over, and an empty one ends up on the next heading when the section is moved.
The macros' half is src/tools/SKW_Sections.bas. The app never changes a draft. Rules only; nothing leaves the PC."""
import os
import re
import zipfile

import refmemory

W = refmemory.W
VAR = "SK Sections"
NAME = re.compile(r"^_SK(H[0-9a-f]{8})(?:_\d+)?$", re.I)
_START = re.compile(r'<w:p(?: [^>]*)?>(?:<w:pPr>.*?</w:pPr>)?', re.S)
_HEAD = re.compile(r'<w:pStyle w:val="(?:Appendix)?Heading\d"/>|<w:pStyle w:val="TOCHeading"/>|<w:outlineLvl ')
_LEAD = re.compile(r"(?:(?:(?:appendix|attachment|annex|section|volume|chapter|part) )?(?:[a-z]|[ivx]+|\d+)(?:[.\-][a-z\d]+)*[\s.:)\-\u2013]+)?")
_OURS = 1999999999                                             # until finish() gives each tag its own number
_MAX = 60000                                                   # Word holds 65,280 characters in one variable


def name(oid):
    return "_SK" + oid


def oid_of(bookmark):
    m = NAME.match(bookmark or "")
    return "H" + m.group(1)[1:].lower() if m else ""


def put(xml, oid):
    if not NAME.match(name(oid or "")):
        return xml
    starts = [m for m in _START.finditer(xml) if not m.group(0).endswith("/>")]
    at = next((m for m in starts if _HEAD.search(m.group(0))), None)
    end = xml.find("</w:p>", at.end()) if at else -1
    if end < 0:
        return xml
    end += len("</w:p>")
    return (xml[:at.end()] + f'<w:bookmarkStart w:id="{_OURS}" w:name="{name(oid)}"/>' + xml[at.end():end]
            + f'<w:bookmarkEnd w:id="{_OURS}"/>' + xml[end:])


def ids_now(M):
    """Every heading has its ID before a setup carries it; one given now is saved with the matrix."""
    import outlinelive as OL
    if any(not o.get("oid") for o in M.outline):
        M.pending = True
    OL.ensure_ids(M)


def rows(entries):
    return [(o["oid"], o.get("title") or o.get("num") or "") for o in entries]


def _number(root):
    """Each of our tags takes a number no other bookmark in the part has. Its end is the next one after it with its number."""
    ours, used, waiting = [], set(), {}
    for el in root.iter(W + "bookmarkStart", W + "bookmarkEnd"):
        i = el.get(W + "id")
        if el.tag == W + "bookmarkStart" and oid_of(el.get(W + "name")):
            ours.append([el, None]); waiting[i] = ours[-1]
        elif el.tag == W + "bookmarkEnd" and i in waiting:
            waiting.pop(i)[1] = el
        else:
            used.add(i)
    n = max([int(i) for i in used if i and i.isdigit()] + [0])
    for a, b in ours:
        n += 1
        a.set(W + "id", str(n))
        if b is not None:
            b.set(W + "id", str(n))
    return {oid_of(a.get(W + "name")) for a, _b in ours}


def _remember(sroot, rows):
    """The memory put in a settings part, in the place Word's order asks for."""
    from lxml import etree
    strip(sroot)
    text = "\u00b6".join(["1"] + ["\u00a6".join((oid, " ".join(re.sub("[\u00a6\u00b6]", " ", words).split()))) for oid, words in rows])
    box = sroot.find(W + "docVars")
    if box is None:
        box = etree.Element(W + "docVars")
        after = [el for el in sroot if isinstance(el.tag, str) and el.tag[len(W):] in
                 ("rsids", "attachedSchema", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures",
                  "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType", "shapeDefaults", "doNotEmbedSmartTags",
                  "decimalSymbol", "listSeparator") or isinstance(el.tag, str) and not el.tag.startswith(W)]
        after[0].addprevious(box) if after else sroot.append(box)
    for k in range(0, len(text), _MAX):
        n = k // _MAX + 1
        etree.SubElement(box, W + "docVar", {W + "name": VAR + (f" {n}" if n > 1 else ""), W + "val": text[k:k + _MAX]})


def finish(path, entries):
    from lxml import etree
    out = lambda t: etree.tostring(t, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(path) as z:
        infos = [(i, z.read(i.filename)) for i in z.infolist()]
    data = {i.filename: b for i, b in infos}
    root = refmemory._parse(data["word/document.xml"])
    there = _number(root)
    keep = [(o, w) for o, w in rows(entries) if o in there]
    if not keep:
        return 0
    new = {"word/document.xml": out(root)}
    if "word/settings.xml" in data:
        sroot = refmemory._parse(data["word/settings.xml"])
    else:                                                      # the plain setup (docxw) has no settings of its own
        sroot = etree.Element(W + "settings", nsmap={"w": W[1:-1]})
        new["[Content_Types].xml"] = data["[Content_Types].xml"].replace(
            b"</Types>", b'<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                         b'wordprocessingml.settings+xml"/></Types>')
        new["word/_rels/document.xml.rels"] = data["word/_rels/document.xml.rels"].replace(
            b"</Relationships>", b'<Relationship Id="rIdSKSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                                 b'settings" Target="settings.xml"/></Relationships>')
    _remember(sroot, keep)
    new["word/settings.xml"] = out(sroot)
    tmp = path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for i, b in infos:
            z.writestr(i, new.pop(i.filename, b))
        for n, b in new.items():
            z.writestr(n, b)
    os.replace(tmp, path)
    return len(keep)


def _plain(t):
    return " ".join((t or "").split()).casefold()


def _reads(text, words):
    """Whether a heading reads as these words, a number typed in front of them aside."""
    t, w = _plain(text), _plain(words)
    return bool(w) and t.endswith(w) and _LEAD.fullmatch(t[:len(t) - len(w)]) is not None


def on(root, words=None):
    gone = {t for m in root.iter(W + "moveFrom") for t in m.iter(W + "t")}      # a tracked move: it is read where it went
    tags, open_ = {}, {}                                       # tags: {oid: the paragraphs with words it covers}; open_: {number: (oid, its paragraph)}

    def walk(el, para):
        for ch in el:
            if ch.tag == W + "bookmarkStart":
                oid = oid_of(ch.get(W + "name"))
                if oid and oid not in tags:                    # Word keeps one of a name; the first is the one
                    tags[oid] = []; open_[ch.get(W + "id")] = (oid, para)
            elif ch.tag == W + "bookmarkEnd":
                oid, at = open_.pop(ch.get(W + "id"), ("", None))
                if oid and not tags[oid] and at is not None and at is para and any((t.text or "").strip() for t in at.iter(W + "t") if t not in gone):
                    tags[oid].append(at)                       # nothing inside it: it is on the line it stands in
            elif ch.tag == W + "t":
                if open_ and para is not None and (ch.text or "").strip() and ch not in gone:
                    for oid, _at in open_.values():
                        if not tags[oid] or tags[oid][-1] is not para:
                            tags[oid].append(para)
            else:
                walk(ch, ch if ch.tag == W + "p" else para)
    walk(root, None)
    out, maybe = {}, {}
    text = lambda p: "".join(t.text or "" for t in p.iter(W + "t"))
    for oid, over in tags.items():                             # over several (Enter at its start, and a new heading typed there): the one with its words
        it = over[0] if len(over) == 1 else next((p for p in over if _reads(text(p), (words or {}).get(oid))), None)
        if it is not None:
            out.setdefault(it, oid)                            # two headings made one: the first one's
    for oid, over in tags.items():
        if oid not in out.values() and len(over) > 1:          # reworded as well: the first can be the new one, the last can be the new one
            for p in over:
                if p not in out:
                    maybe.setdefault(p, []).append(oid)
    return out, maybe


def kept(path):
    rows = refmemory.joined(path, VAR).split("\u00b6")
    return dict(r.split("\u00a6")[:2] for r in rows[1:] if "\u00a6" in r) if rows[0] == "1" else {}


def strip(root):
    return refmemory.strip(root, VAR)
