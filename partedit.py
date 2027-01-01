"""A Quick Part out to Word and back with nothing lost (QP-3, open item 269).

A Quick Part's file keeps it in its glossary: a small document of its own, with its own styles, lists, headers and
pictures beside it. out() makes that small document the main one, so Word opens the part as built; back() puts what Word
saved where the part was: the content, and the styles, lists, headers and pictures Word saved with it. What Word knows
about the part and a document does not show (its name, category, menu, description, how it goes in) is copied from the
part it came from. Before this, a part saved back came home without its styles and its lists.

Only the parts the content reaches by its relationships travel. Nothing leaves the PC."""
import copy, hashlib, os, posixpath, re, uuid, zipfile

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
NS = {"w": W}
WML = "application/vnd.openxmlformats-officedocument.wordprocessingml."
MAIN, GLOSS = WML + "document.main+xml", WML + "document.glossary+xml"
STAY = ("glossaryDocument", "attachedTemplate", "webSettings", "customXml")       # not part of a Quick Part
HEAD = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def _q(t):
    return f"{{{W}}}{t}"


def _xml(b):
    return etree.fromstring(b, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=True))


def _bytes(root):
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _rels_of(name):
    return posixpath.join(posixpath.dirname(name), "_rels", posixpath.basename(name) + ".rels")


def _types(data):
    """name -> content type, from the file's own list."""
    root = _xml(data["[Content_Types].xml"])
    over = {e.get("PartName", "").lstrip("/").lower(): e.get("ContentType") for e in root.findall(f"{{{CT}}}Override")}
    ext = {e.get("Extension", "").lower(): e.get("ContentType") for e in root.findall(f"{{{CT}}}Default")}
    return lambda n: over.get(n.lower()) or ext.get(n.rsplit(".", 1)[-1].lower()) or "application/octet-stream"


def _reached(data, main, to):
    """Everything main reaches, moved to the folder `to`: ({new name: bytes}, {new name: content type}, rels of main)."""
    kind, home = _types(data), posixpath.dirname(main)
    new, files, types = {main: posixpath.join(to, "document.xml")}, {}, {}
    wait, main_rels = [main], None
    while wait:
        at = wait.pop()
        root = _xml(data[_rels_of(at)]) if _rels_of(at) in data else etree.Element(f"{{{PR}}}Relationships", nsmap={None: PR})
        for r in list(root):
            if not isinstance(r.tag, str):
                continue
            typ = (r.get("Type") or "").rsplit("/", 1)[-1]
            if typ in STAY:
                root.remove(r)
                continue
            if r.get("TargetMode") == "External":
                continue
            tgt = r.get("Target") or ""
            part = tgt.lstrip("/") if tgt.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname(at), tgt))
            if part not in data:
                root.remove(r)
                continue
            if part not in new:
                rel = posixpath.relpath(part, home)
                name = posixpath.join(to, rel if not rel.startswith("..") else "media/" + posixpath.basename(part))
                stem, ext = posixpath.splitext(name)
                n = 2
                while name in new.values():
                    name = f"{stem}_{n}{ext}"; n += 1
                new[part] = name
                files[name], types[name] = data[part], kind(part)
                wait.append(part)
            r.set("Target", posixpath.relpath(new[part], posixpath.dirname(new[at])))
        if at == main:
            main_rels = root
        elif len(root):
            files[_rels_of(new[at])] = _bytes(root)
    return files, types, main_rels


def _add_rel(rels, typ, target):
    ids, n = {r.get("Id") for r in rels}, 1
    while f"rIdSK{n}" in ids:
        n += 1
    etree.SubElement(rels, f"{{{PR}}}Relationship", Id=f"rIdSK{n}", Type=f"{R}/{typ}", Target=target)


def _write(path, files, types):
    ct = etree.Element(f"{{{CT}}}Types", nsmap={None: CT})
    etree.SubElement(ct, f"{{{CT}}}Default", Extension="rels", ContentType="application/vnd.openxmlformats-package.relationships+xml")
    etree.SubElement(ct, f"{{{CT}}}Default", Extension="xml", ContentType="application/xml")
    for n in sorted(types):
        etree.SubElement(ct, f"{{{CT}}}Override", PartName="/" + n, ContentType=types[n])
    root = etree.Element(f"{{{PR}}}Relationships", nsmap={None: PR})
    etree.SubElement(root, f"{{{PR}}}Relationship", Id="rId1", Type=f"{R}/officeDocument", Target="word/document.xml")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".part"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", _bytes(ct)); z.writestr("_rels/.rels", _bytes(root))
            for n in sorted(files):
                z.writestr(n, files[n])
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):                    # stopped part-way: no half file left
            os.remove(tmp)
    return path


def _own_styles(styles, body, whole):
    """4.379.0 (D6): the glossary's styles (bytes) with each one the part names and only the file's own text has (whole, its
    styles), and what it is based on. Without it Word shows the words as Normal, and saves them so."""
    have, main = _xml(styles), {s.get(_q("styleId")): s for s in _xml(whole).iter(_q("style"))}
    held = {s.get(_q("styleId")) for s in have.iter(_q("style"))}
    want = [e.get(_q("val")) for e in body.iter(_q("pStyle"), _q("rStyle"), _q("tblStyle"))]
    n = 0
    while want:
        sid = want.pop()
        if sid in held or sid not in main:
            continue
        held.add(sid); n += 1
        have.append(copy.deepcopy(main[sid]))
        want += [e.get(_q("val")) for e in main[sid].iter(_q("basedOn"), _q("link"), _q("next"))]
    return _bytes(have) if n else styles


def out(got, path):
    """Writes the part (partvariant.load's answer) as a Word document of its own at path. Returns path."""
    _names, data, g, root, dp = got
    files, types, rels = _reached(data, g, "word")
    if not any(t == WML + "styles+xml" for t in types.values()) and "word/styles.xml" in data:      # a glossary with no styles: the file's
        files["word/styles.xml"], types["word/styles.xml"] = data["word/styles.xml"], WML + "styles+xml"
        _add_rel(rels, "styles", "styles.xml")
    elif "word/styles.xml" in data:
        at = next((n for n, t in types.items() if t == WML + "styles+xml"), "")
        if at in files:
            files[at] = _own_styles(files[at], dp.find("w:docPartBody", NS), data["word/styles.xml"])
    doc = etree.Element(_q("document"), nsmap={**{k: v for k, v in root.nsmap.items() if k}, "w": W, "r": R})
    for a, v in root.attrib.items():                   # mc:Ignorable goes with the names it ignores
        doc.set(a, v)
    b = etree.SubElement(doc, _q("body"))
    for c in dp.find("w:docPartBody", NS):
        b.append(copy.deepcopy(c))
    if not len(b) or b[-1].tag != _q("sectPr"):
        etree.SubElement(b, _q("sectPr"))
    files["word/document.xml"], types["word/document.xml"] = _bytes(doc), MAIN
    files["word/_rels/document.xml.rels"] = _bytes(rels)
    return _write(path, files, types)


def read(path):
    """{name: bytes} of a Word file; None when it is not one."""
    try:
        with zipfile.ZipFile(path) as z:
            data = {n: z.read(n) for n in z.namelist()}
        rels = _xml(data["_rels/.rels"])
        main = next(r.get("Target").lstrip("/") for r in rels if (r.get("Type") or "").endswith("/officeDocument"))
        if _xml(data[main]).find("w:body", NS) is None:
            return None
        return data, main
    except (OSError, zipfile.BadZipFile, KeyError, StopIteration, etree.XMLSyntaxError):
        return None


def same(a, b):
    """True when the two Word files hold the same parts: nothing was saved in Word."""
    x, y = read(a), read(b)
    return x is not None and y is not None and x[0] == y[0]


def has_content(body):
    return any(True for b in ([body] if isinstance(body, etree._Element) else body) for _e in b.iter(_q("t"), _q("drawing"), _q("pict"), _q("object"), _q("tbl"), _q("instrText"), _q("br"), _q("sdt")))


def back(got, saved, folder, label="part"):
    """What Word saved, as the part's new file: (path, "") or (None, "missing" or "empty"). got: the part it came from."""
    return _as_part(saved, folder, label, copy.deepcopy(got[4].find("w:docPartPr", NS)))


def fresh(saved, folder, name, category="", gallery=""):
    """A Word file as a new Quick Part's file (QP-6: Save as a Quick Part in Word): the same answer as back(). gallery:
    the Word menu's name in the file; "" puts a table in Tables and anything else in Quick Parts."""
    r = read(saved)
    if r is not None and not gallery:
        first = [c for c in _xml(r[0][r[1]]).find("w:body", NS) if c.tag == _q("tbl") or (c.tag == _q("p") and has_content([c]))]
        gallery = "tbls" if first and first[0].tag == _q("tbl") else "docParts"
    pr = etree.Element(_q("docPartPr"), nsmap={"w": W})

    def put(at, tag, val=None):
        e = etree.SubElement(at, _q(tag))
        if val is not None:
            e.set(_q("val"), val)
        return e
    put(pr, "name", name)
    cat = put(pr, "category")
    put(cat, "name", category or "General"); put(cat, "gallery", gallery)
    put(put(pr, "behaviors"), "behavior", "content")
    put(pr, "guid", "{" + str(uuid.uuid4()).upper() + "}")
    return _as_part(saved, folder, name, pr)


def _as_part(saved, folder, label, pr):
    r = read(saved)
    if r is None:
        return None, "missing"
    data, main = r
    doc = _xml(data[main])
    body = doc.find("w:body", NS)
    if len(body) and body[-1].tag == _q("sectPr"):
        body.remove(body[-1])
    if not has_content(body):
        return None, "empty"
    if body[-1].tag != _q("p"):                        # Word wants a paragraph last in a Quick Part
        etree.SubElement(body, _q("p"))
    files, types, rels = _reached(data, main, "word/glossary")
    gd = etree.Element(_q("glossaryDocument"), nsmap={**{k: v for k, v in doc.nsmap.items() if k}, "w": W, "r": R})
    for a, v in doc.attrib.items():
        gd.set(a, v)
    dp = etree.SubElement(etree.SubElement(gd, _q("docParts")), _q("docPart"))
    dp.append(pr)
    pb = etree.SubElement(dp, _q("docPartBody"))
    for c in list(body):
        pb.append(c)
    g = "word/glossary/document.xml"
    files[g], types[g] = _bytes(gd), GLOSS
    files["word/glossary/_rels/document.xml.rels"] = _bytes(rels)
    empty = etree.Element(_q("document"), nsmap={"w": W})
    etree.SubElement(etree.SubElement(empty, _q("body")), _q("p"))
    files["word/document.xml"], types["word/document.xml"] = _bytes(empty), MAIN
    mr = etree.Element(f"{{{PR}}}Relationships", nsmap={None: PR})
    sty = next((n for n, t in types.items() if t == WML + "styles+xml"), None)
    if sty:
        files["word/styles.xml"], types["word/styles.xml"] = files[sty], WML + "styles+xml"
        _add_rel(mr, "styles", "styles.xml")
    _add_rel(mr, "glossaryDocument", "glossary/document.xml")
    files["word/_rels/document.xml.rels"] = _bytes(mr)
    h = hashlib.sha256(b"".join(n.encode() + files[n] for n in sorted(files))).hexdigest()[:12]
    safe = re.sub(r"[^A-Za-z0-9]+", "_", label).strip("_")[:40] or "part"
    return _write(os.path.join(folder, f"qp_{safe}-{h}.docx"), files, types), ""
