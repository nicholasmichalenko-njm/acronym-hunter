"""Quick Parts in a standard (3.22.0): the building blocks a template made from the standard carries.

Picked from any template or Word document (.dotx, .dotm, .docx), which is read once and never written; macros never run,
only the XML is read. A copy of the source file is kept with this PC's standards (<config>\\production_parts, the same
folder as covers and back covers, never the program folder), so the standard can put the entries into every template it
makes. Make a template copies them in with their pictures and styles and, when the standard says so, puts every one in
the Quick Parts gallery under its category (Word lists them by category, then name). 3.48.0: their fonts and sizes follow
the template (the profile's), unless a Quick Part is marked Keep its own fonts."""
import copy, hashlib, os, re, shutil

import prodparts as PP
from lxml import etree
from prodengine.engine.pkg import Package, NS, PR
from prodengine.engine.ops import glossary as G

QUICK_GALLERY = "docParts"            # Word's Quick Parts gallery
QP_ALLOWED = ("word/glossary/*", "package|parts", "package|media")   # the glossary, its parts and (3.42.0) the pictures in it


def gallery_name(g):
    return G.GALLERIES.get(g or "", g or "no gallery")


def read(path):
    """[{name, category, gallery, description, text, pictures}] of a file's Quick Parts; [] when it has none."""
    pkg = Package(path)
    return [{k: e[k] for k in ("name", "category", "gallery", "description", "text", "pictures")} for e in G.entries(pkg)]


def keep_source(config_dir, path):
    """A copy of the source file in the standards' parts folder (once per distinct file). Returns its file name."""
    with open(path, "rb") as f:
        data = f.read()
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", os.path.splitext(os.path.basename(path))[0])[:40] or "quickparts"
    ext = os.path.splitext(path)[1].lower() if os.path.splitext(path)[1].lower() in (".dotx", ".dotm", ".docx") else ".dotx"
    name = f"qp_{stem}_{hashlib.sha256(data).hexdigest()[:8]}{ext}"
    folder = PP.parts_dir(config_dir)
    os.makedirs(folder, exist_ok=True)
    dst = os.path.join(folder, name)
    if not os.path.isfile(dst):
        shutil.copyfile(path, dst)
    return name


def op_quick_parts(pkg, entries, parts_dir, one_gallery=False, std=None):
    """Copy the standard's Quick Parts into the template from their kept sources, each under its name, category and Word
    menu. one_gallery puts the ones listed on the standards page itself in the Quick Parts gallery; a part from a set
    ("entry_category" says so) always keeps the menu on its row (QP-1). With std, the captions and page numbers inside
    them are written from Formatting. A missing source or a name already in the template is reported, never guessed."""
    by_src, missing = {}, []
    for e in entries or []:
        src = os.path.join(parts_dir or "", e.get("source") or "")
        if not e.get("name") or not os.path.isfile(src):
            missing.append(e.get("name") or "(no name)")
            continue
        by_src.setdefault(src, []).append(e)
    copied, skipped = [], []
    for src, es in by_src.items():
        try:
            r = G.op_provision(pkg, src, [_wanted(e, one_gallery) for e in es])
        except G.Refused as ex:
            skipped += [(e["name"], str(ex)) for e in es]
            continue
        copied += [n for n in r.get("copied", [])]
        skipped += list(r.get("skipped", []))
    want = {e["name"]: e for e in entries or [] if e.get("name") in copied}
    if copied:
        G.check_unique(pkg)
        _remember(pkg, want, parts_dir)
    styles = sync_styles(pkg) if copied else {}
    follow = [n for n in copied if not (want.get(n) or {}).get("as_built") and not (want.get(n) or {}).get("made_here")]
    # (one built here already takes the standard's styles; its line sizes were chosen in the builder)
    fonts = follow_fonts(pkg, follow) if follow else 0
    fields = {}
    if copied and std:
        import partfields
        fields = partfields.write(pkg, std)
    return {"copied": copied, "skipped": skipped, "missing": missing, "styles_added": styles.get("added", []),
            "styles_matched": styles.get("matched", 0), "fonts_followed": fonts, "field_changes": fields.get("field_changes", []),
            "captions_written": fields.get("captions", 0), "page_numbers_written": fields.get("pages", 0),
            "captions_left": fields.get("left", [])}


def _remember(pkg, want, parts_dir):
    """QP-4: each Quick Part just put in carries which one it is and what it looks like now (partmark). The look is
    read from its own file, so a rename, a menu or a numbering rule changes no part."""
    import partmark as PM
    g, kept = G.gloss_part(pkg), {}
    pkg.touch(g)
    for x in G.entries(pkg):
        e = want.get(x["name"])
        if e is None:
            continue
        src = os.path.join(parts_dir or "", e.get("source") or "")
        s = kept.setdefault(src, None) or Package(src)
        kept[src] = s
        try:
            own = G.find(s, e.get("entry") or e["name"], e.get("entry_category")) if e.get("entry_category") is not None else \
                G.find(s, e.get("entry") or e["name"])
        except G.Refused:
            own = next((y for y in G.entries(s) if y["name"] == (e.get("entry") or e["name"])), None)
        if own is not None:
            pkg.mark(x["el"])
            body = x["el"].find("w:docPartBody", NS)
            PM.stamp(body, e.get("part") or e["name"], PM.mark(s, G.gloss_part(s), own["el"].find("w:docPartBody", NS)), is_table(x))


def is_table(x):
    """A Quick Part that is a table design: its first thing is a table and it is not a header, a footer or a cover."""
    if x.get("gallery") in ("hdrs", "ftrs", "coverPg", "wmks") or any(w in (x.get("category") or "").casefold() for w in ("header", "footer", "cover")):
        return False
    body = x["el"].find("w:docPartBody", NS)
    first = next((c for c in body if c.tag == _w("tbl") or (c.tag == _w("p") and "".join(c.itertext()).strip())), None)
    return first is not None and first.tag == _w("tbl")


def _wanted(e, one_gallery):
    """The entry as glossary.op_provision takes it: where it is in its file, and what it is called in the template."""
    gal = e.get("gallery") or ""
    if one_gallery and "entry_category" not in e and not (e.get("made_here") and gal):   # 3.42.0: one built here keeps its own
        gal = QUICK_GALLERY
    return {"entry": e.get("entry") or e["name"], "entry_category": e.get("entry_category"), "name": e["name"],
            "category": e.get("category") or "", "gallery": gal}


SYMBOL_FONTS = ("symbol", "wingdings", "wingdings 2", "wingdings 3", "webdings", "zapfdingbats", "marlett", "segoe ui symbol",
                "ms gothic")       # check boxes, arrows and bullets keep their font: the character means something only in it


def follow_fonts(pkg, names):
    """3.48.0: the named Quick Parts take the template's fonts and sizes. Typed fonts and sizes inside them (w:rFonts,
    w:sz, w:szCs on runs and paragraph marks) come off, so the styles, which already match the template (sync_styles),
    decide; a run in a symbol font keeps its font. A Quick Part marked Keep its own fonts is not touched. Returns how
    many typed settings came off."""
    g = G.gloss_part(pkg)
    if not g or not names:
        return 0
    want, n = set(names), 0
    pkg.touch(g)
    for dp in pkg.tree(g).iter(_w("docPart")):
        nm = dp.find("w:docPartPr/w:name", NS)
        if nm is None or nm.get(_w("val")) not in want:
            continue
        body = dp.find("w:docPartBody", NS)
        if body is None:
            continue
        for rpr in body.iter(_w("rPr")):
            f = rpr.find("w:rFonts", NS)
            if f is not None and any(str(v).strip().lower() in SYMBOL_FONTS for v in f.attrib.values()):
                continue
            if rpr.getparent() is not None and etree.QName(rpr.getparent()).localname == "r" and \
                    rpr.getparent().find("w:sym", NS) is not None:
                continue
            for tag in ("rFonts", "sz", "szCs"):
                for x in rpr.findall(f"w:{tag}", NS):
                    rpr.remove(x)
                    n += 1
        if n:
            pkg.mark(dp)
    return n


STYLES_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles"
STYLES_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"


def _w(tag):
    return f"{{{NS['w']}}}{tag}"


def sync_styles(pkg):
    """3.22.0: the template's styles drive its Quick Parts. Every style a Quick Part uses (and the styles it is based on)
    takes the template's own definition in the Quick Parts' styles part too, so a part looks the same in the gallery and
    where it is put, whenever it was added. A style the template does not have is added to the template from the part
    and reported. Returns {"added": [style names], "matched": n}."""
    g = G.gloss_part(pkg)
    main_s = pkg.word_part("/styles")
    if not g or not main_s:
        return {"added": [], "matched": 0}
    gs = next((t for (typ, t, mode) in pkg.rels_of(g).values() if typ.endswith("/styles") and mode != "External"), None)
    if gs is None:                                    # the Quick Parts had no styles of their own: they take the template's
        gs = "word/glossary/styles.xml"
        pkg.add_part(gs, copy.deepcopy(pkg.tree(main_s)), STYLES_CT)
        rels = G._rels_tree(pkg, g)
        r = etree.SubElement(rels, f"{{{PR}}}Relationship")
        r.set("Id", G._new_rid(rels)); r.set("Type", STYLES_REL); r.set("Target", "styles.xml")
    pkg.touch(gs); pkg.touch(main_s)
    groot, mroot = pkg.tree(gs), pkg.tree(main_s)
    G.match_styles(pkg, g, gs, mroot)                 # QP-1: by name first, so one name is never two styles
    sid = _w("styleId")
    mby = {x.get(sid): x for x in mroot.findall("w:style", NS)}
    gby = {x.get(sid): x for x in groot.findall("w:style", NS)}
    todo = {el.get(_w("val")) for root in G.stories_of(pkg, g) for el in root.iter(*G.STYLE_REFS)}
    seen, added, matched = set(), [], 0
    while todo:
        k = todo.pop()
        if not k or k in seen:
            continue
        seen.add(k)
        src = mby.get(k)
        if src is None and k in gby:                  # a style the template lacks: the template takes the part's
            src = copy.deepcopy(gby[k])
            G.copy_list_of_style(pkg, g, pkg.main, src)
            mroot.append(src); pkg.mark(src); mby[k] = src
            nm = src.find("w:name", NS)
            added.append(nm.get(_w("val")) if nm is not None else k)
        if src is None:
            continue
        new = copy.deepcopy(src)
        if k in gby:
            gby[k].addprevious(new); groot.remove(gby[k])
        else:
            groot.append(new)
        pkg.mark(new); gby[k] = new; matched += 1
        for tag in ("basedOn", "next", "link"):
            x = src.find(f"w:{tag}", NS)
            if x is not None:
                todo.add(x.get(_w("val")))
    return {"added": added, "matched": matched}


def as_design(path, name, kind="header", part=""):
    """3.25.0: a Quick Part made into a part's header or footer, kept whole (its tables at their inch widths, tab stops,
    pictures and fields): {kind: xml, kind + "_media": [pictures]}, the shape the standard's hf_designs keep. The
    source file is only read. None when the Quick Part is not in it."""
    import base64
    import posixpath
    pkg = Package(path)
    hit = next((e for e in G.entries(pkg) if e["name"] == name), None)
    if hit is None:
        return None
    W = NS["w"]
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    root = etree.Element(f"{{{W}}}{'hdr' if kind == 'header' else 'ftr'}", nsmap={"w": W, "r": R})
    body = copy.deepcopy(hit["el"].find("w:docPartBody", NS))
    import partmark as PM                                # QP-6: a header made from a Quick Part remembers which one
    PM.stamp(body, part or name, PM.mark(pkg, G.gloss_part(pkg), body))
    for ch in body:
        if etree.QName(ch).localname == "sectPr":
            continue
        root.append(copy.deepcopy(ch))
    if not len(root) or etree.QName(root[-1]).localname != "p":
        etree.SubElement(root, f"{{{W}}}p")              # Word needs a header or footer to end with a paragraph
    xml = etree.tostring(root, encoding="unicode")
    used = set(re.findall(r'r:(?:embed|id|link)="([^"]+)"', xml))
    g = G.gloss_part(pkg)
    media = []
    for rid, (typ, t, mode) in pkg.rels_of(g).items():
        if rid in used and mode != "External" and typ.endswith("/image") and t in pkg.raw:
            media.append({"rid": rid, "name": posixpath.basename(t), "type": typ, "ct": pkg.content_type("/" + t),
                          "b64": base64.b64encode(pkg.raw[t]).decode("ascii")})
    return {kind: xml, kind + "_media": media}
