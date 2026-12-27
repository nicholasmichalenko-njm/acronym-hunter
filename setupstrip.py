"""Strip setup (3.60.0): a clean copy of a volume with the setup taken out, before it goes out. Make the setup writes
hidden reference text into each section (the RFP's words, PM direction, captures, notes, the Lead and Due line) in the
SK styles, and file properties naming the matrix; authors write around them. This removes every paragraph in an SK
setup style, the SK styles themselves once nothing uses them, and the Stationkeeper file properties, and says how many.
Bookmarks, comment anchors and section breaks inside a removed paragraph are kept (moved to the paragraph beside it),
so the TOC's bookmarks and the page layout stay whole. The volume read is never changed: the result is a new file.

strip(src, out=None) -> {"out", "paragraphs", "styles", "properties", "by_style": {style name: n}, "comments": n, "tags": n,
                          "references": n, "details": n}
3.86.0: the references and notes for authors Make the setup put on the headings as Word comments (by Stationkeeper)
come out too; a person's own comments stay. 4.347.0: so does what Update Field Codes remembers of the references (refmemory)
and, from 4.353.0, of the headings (sectiontags).
4.353.0 (HT-1): and Stationkeeper's hidden tags with the template's name (sktags); Word's own bookmarks stay.
4.354.1 (error E27): and the names in the file's own details (_details)."""
import os, re, zipfile

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_SETUP = re.compile(r"^SK ?(RFP|Customer|Library|PM|Setup|Capture|Topic)")
_KEEP_TAGS = (W + "bookmarkStart", W + "bookmarkEnd", W + "commentRangeStart", W + "commentRangeEnd")


def _parser():
    return etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)


def _setup_styles(styles_root):
    """{style id: name} of the setup's styles."""
    out = {}
    if styles_root is None:
        return out
    for s in styles_root.iter(W + "style"):
        sid = s.get(W + "styleId") or ""
        nm = s.find(W + "name")
        name = nm.get(W + "val") if nm is not None else sid
        if _SETUP.match(name or "") or _SETUP.match(sid):
            out[sid] = name
    return out


def _strip_tree(root, ids, counts):
    """Remove the setup's paragraphs from one part (the body, a header, a footer). Returns how many."""
    n = 0
    for p in list(root.iter(W + "p")):
        ps = p.find(f"{W}pPr/{W}pStyle")
        sid = ps.get(W + "val") if ps is not None else ""
        if sid not in ids and not (sid and _SETUP.match(sid)):    # defined, or only named in the paragraph
            continue
        parent = p.getparent()
        keep = [el for el in p.iter() if el.tag in _KEEP_TAGS]
        sect = p.find(f"{W}pPr/{W}sectPr")
        if sect is not None:                              # a section break: keep the paragraph, drop its text and style
            for ch in list(p):
                if ch.tag != W + "pPr":
                    p.remove(ch)
            ps.getparent().remove(ps)
            for el in keep:
                p.append(el)
        else:
            sib = p.getnext()
            while sib is not None and sib.tag != W + "p":
                sib = sib.getnext()
            prev = p.getprevious()
            while prev is not None and prev.tag != W + "p":
                prev = prev.getprevious()
            for el in keep:
                if el.tag.endswith("Start") and sib is not None:
                    ppr = sib.find(W + "pPr")
                    (ppr.addnext(el) if ppr is not None else sib.insert(0, el))
                elif prev is not None:
                    prev.append(el)
                elif sib is not None:
                    sib.append(el)
            parent.remove(p)
            if parent.tag == W + "tc" and parent.find(W + "p") is None:     # a table cell keeps one paragraph
                etree.SubElement(parent, W + "p")
        nm = ids.get(sid, sid)
        counts[nm] = counts.get(nm, 0) + 1
        n += 1
    return n


# the file's own details that name people, the company or the work, with the words a field shows each one by
_DETAILS = {"docProps/core.xml": {"creator": "", "lastModifiedBy": "", "title": "Title", "subject": "Subject", "keywords": "Keywords",
                                  "description": "Comments", "category": "Category"},
            "docProps/app.xml": {"Company": "Company", "Manager": "Manager", "Template": ""}}


def _shown(data):
    """The details the pages themselves show, by their element's name: a DOCPROPERTY or TITLE field, or a content control
    tied to one. Word fills these in again from the file's details, so taking one out would leave a blank or an error."""
    said, tied = [], []                                   # each field's instruction on its own line; the controls' paths
    for n, b in data.items():
        if re.match(r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$", n):
            for el in etree.fromstring(b, parser=_parser()).iter(W + "fldChar", W + "instrText", W + "fldSimple", W + "dataBinding"):
                if el.tag == W + "instrText":
                    said.append(el.text or "")
                elif el.tag == W + "dataBinding":
                    tied.append(el.get(W + "xpath") or "")
                else:
                    said.append("\n" + (el.get(W + "instr") or ""))
    text = "".join(said)
    return {tag for names in _DETAILS.values() for tag, word in names.items()
            if (word and re.search(rf'^\s*((DOCPROPERTY|INFO)\s+"?)?{word}\b', text, re.I | re.M))
            or (word and any(re.search(rf"[:/]{tag}\[", x) for x in tied))}


def _details(data):
    """4.354.1 (error E27): the author, who saved it last, the title and the other details that name someone come out of the
    copy. One the pages show stays (_shown). Returns how many were taken out."""
    n, shown = 0, _shown(data)
    for part, names in _DETAILS.items():
        if part not in data:
            continue
        root = etree.fromstring(data[part], parser=_parser())
        for el in list(root):
            tag = etree.QName(el).localname if isinstance(el.tag, str) else ""
            if tag in names and tag not in shown:
                n += bool((el.text or "").strip())
                root.remove(el)
        data[part] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    return n


def _template(data):
    """4.356.0 (open item D51): the folder and name of the attached template, which Word keeps beside the settings. A copy
    with none is on Word's own Normal; its styles are already in the file. Returns how many were taken out."""
    rels, n = "word/_rels/settings.xml.rels", 0
    if "word/settings.xml" not in data:
        return 0
    if rels in data:
        root = etree.fromstring(data[rels], parser=_parser())
        for el in list(root):
            if (el.get("Type") or "").endswith("/attachedTemplate"):
                root.remove(el); n += 1
        data[rels] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    if b"attachedTemplate" in data["word/settings.xml"]:
        root = etree.fromstring(data["word/settings.xml"], parser=_parser())
        for el in list(root.iter(W + "attachedTemplate")):
            el.getparent().remove(el)
        data["word/settings.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    return n


def strip(src, out=None):
    import filesafety as FS
    out = out or FS.new_path(src, "stripped")
    FS.guard(out, src)
    with zipfile.ZipFile(src) as zin:
        names = zin.namelist()
        data = {n: zin.read(n) for n in names}
    styles_root = etree.fromstring(data["word/styles.xml"], parser=_parser()) if "word/styles.xml" in data else None
    ids = _setup_styles(styles_root)
    counts, total, tags = {}, 0, 0
    parts = [n for n in names if re.match(r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$", n)]
    still = set()
    for n in parts:
        root = etree.fromstring(data[n], parser=_parser())
        total += _strip_tree(root, ids, counts)
        for ps in root.iter(W + "pStyle"):
            still.add(ps.get(W + "val"))
        data[n] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    gone_styles = 0
    if styles_root is not None:
        for s in list(styles_root.iter(W + "style")):
            sid = s.get(W + "styleId")
            if sid in ids and sid not in still:
                s.getparent().remove(s); gone_styles += 1
        data["word/styles.xml"] = etree.tostring(styles_root, xml_declaration=True, encoding="UTF-8", standalone=True)
    import setupcomments as SCM                          # 3.86.0: the references for authors, as Word comments
    comments = SCM.strip_tree(data)
    references = 0
    import sktags
    for n in names:                                      # 4.353.0 (HT-1): last, when each bookmark is where it stays
        if re.match(r"word/.*\.xml$", n) and sktags.PREFIX.encode() in data[n]:
            root = etree.fromstring(data[n], parser=_parser())
            got = sktags.strip(root)
            if got:
                tags += got
                data[n] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    if "word/settings.xml" in data:                      # 4.347.0 (RF-3): what Update Field Codes remembers of the references
        import refmemory, sectiontags
        sroot = etree.fromstring(data["word/settings.xml"], parser=_parser())
        references, headings = refmemory.strip(sroot), sectiontags.strip(sroot)
        if references or headings:
            data["word/settings.xml"] = etree.tostring(sroot, xml_declaration=True, encoding="UTF-8", standalone=True)
    props = 0
    if "docProps/custom.xml" in data:
        croot = etree.fromstring(data["docProps/custom.xml"], parser=_parser())
        for pr in list(croot):
            if sktags.PROPERTY.match(pr.get("name") or ""):
                croot.remove(pr); props += 1
        for i, pr in enumerate(croot, 2):                 # property ids stay 2, 3, 4... as Word expects
            pr.set("pid", str(i))
        data["docProps/custom.xml"] = etree.tostring(croot, xml_declaration=True, encoding="UTF-8", standalone=True)
    details = _details(data) + _template(data)
    tmp = out + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for n in names:
            zout.writestr(n, data[n])
    os.replace(tmp, out)
    return {"out": out, "paragraphs": total, "styles": gone_styles, "properties": props, "by_style": counts, "comments": comments,
            "tags": tags, "references": references, "details": details}
