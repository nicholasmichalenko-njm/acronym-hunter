"""Pictures in a draft that are older than the approved one (4.358.0, ID-2; claude/stationkeeper-documents-hub-direction.md, "When a new
draft comes in: lost edits and old pictures"; his pick 2026-12-27, "Name it, and swap it in the Word copy").

The right picture is the newest version marked Approved As-Is or Approved with Changes in the effort's Graphics Review. A
draft's picture is matched to a version by its file, or, when Word made it smaller, by how it looks: no part of it may
differ (NEAR), and where two versions differ it must be clearly the one and not the other (CLEARLY). A picture that is not
matched for certain, or was never reviewed, is not mentioned. The limits were measured on 300 drawn figures made smaller
and saved as JPEG: nowhere more than 18 of 255 away from their own version, while a changed label was 26 or more.

old(path, folder) -> [{"name", "k", "is", "approved", "how", "file", "w", "h", "old_w", "old_h", "pid"}]
swap(root, parts, pics, ids, author, when) -> [(the paragraph for the comment, done, picture)], in a copy being written
said(q, done) -> the comment
Rules only (No AI); nothing leaves the PC; the draft and the review are only read."""
import copy, functools, hashlib, io, os, posixpath, zipfile

from lxml import etree

import diag
import grmodel as G
import grnum
import grstore

LOOK, NEAR = 160, 24                                     # how wide it is compared at, and the most any spot may differ
CLOSE_UP, DIFFERS, CLEARLY = 480, 24, 0.5
SHAPE = 0.02                                             # width to height, this much apart at most
_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
_IMAGE = _R + "/image"
TYPES = {"png": "image/png", "jpg": "image/jpeg", "gif": "image/gif", "bmp": "image/bmp", "tif": "image/tiff"}


# ------------------------------------------------------------------ how a picture looks
def _picture(data):
    import imgops
    im = imgops._open(data)
    return None if im is None else imgops.on_white(im).convert("RGB")


def _at(im, width):
    from PIL import Image
    import numpy as np
    return np.asarray(im.resize((width, max(1, round(width * im.height / im.width))), Image.BILINEAR), dtype=np.int16)


@functools.lru_cache(maxsize=256)
def _version_looks(path):
    """(width, height, small, close up) of a reviewed picture: its file is named by its contents, so it never changes."""
    try:
        with open(path, "rb") as f:
            im = _picture(f.read())
    except OSError:
        return None
    if im is None:
        return None
    return im.width, im.height, _at(im, LOOK), _at(im, min(CLOSE_UP, im.width))


def _apart(a, b):
    import numpy as np
    h = min(a.shape[0], b.shape[0])
    return np.abs(a[:h] - b[:h]).max(axis=2)


def _match(data, versions):
    """The one of the versions [(key, file path, file name)] this picture shows, for certain, or None."""
    sha = hashlib.sha256(data).hexdigest()
    same = [k for k, _p, f in versions if f.split(".")[0] == sha]
    if same:
        return same[-1]                                   # the same file kept as two versions: the later one
    im = _picture(data)
    if im is None:
        return None
    small, near = _at(im, LOOK), []
    for k, p, _f in versions:
        v = _version_looks(p)
        if v is None or abs(v[0] / v[1] * im.height / im.width - 1) > SHAPE or _apart(small, v[2]).max() > NEAR:
            continue
        near.append((k, p))
    if len(near) < 2:
        return near[0][0] if near else None
    from PIL import Image
    width = min([CLOSE_UP, im.width] + [_version_looks(p)[0] for _k, p in near])
    x, looks = _at(im, width), []
    for k, p in near:
        v = _version_looks(p)[3]
        if v.shape[1] != width:
            with open(p, "rb") as f:
                v = _at(_picture(f.read()), width)
        looks.append((k, v))
    looks.sort(key=lambda q: float(_apart(x, q[1]).mean()))
    best = looks[0]
    for _k, v in looks[1:]:
        h = min(x.shape[0], best[1].shape[0], v.shape[0])      # one cut a little at the foot has fewer rows
        a, b, c = x[:h], best[1][:h], v[:h]
        there = _apart(b, c) > DIFFERS
        if not there.any() or _apart(a, b)[there].mean() > CLEARLY * _apart(a, c)[there].mean():
            return None                                   # two versions this picture could be
    return best[0]


# ------------------------------------------------------------------ the review and the draft
def _reviewed(folder):
    """(store, effort, {picture id: picture}) of the pictures with an approved version and an older one."""
    if not folder or not os.path.isdir(folder):          # looking makes no review
        return None, None, {}
    st = grstore.Store(folder)
    if not st.efforts():
        return None, None, {}
    eid, out = st.current(), {}
    for p in G.live_pictures(st.read_saved(eid) or {"pics": []}):
        good = [v for v in G.live_versions(p) if G.strictest(v) in (G.APPROVED_AS_IS, G.WITH_CHANGES)]
        if good and any(v["n"] < good[-1]["n"] and v["file"] != good[-1]["file"] for v in p["versions"]):
            out[p["id"]] = (p, good[-1])
    return st, eid, out


def _blips(body):
    """Each picture of the document as it will be printed: not Word's second copy for older readers, not one deleted."""
    import app_gui as A
    gone = {f"{{{_W}}}del", f"{{{_W}}}moveFrom"}
    return [b for b in body.iter(f"{{{_A}}}blip") if not A._in_fallback(b) and not any(a.tag in gone for a in b.iterancestors())]


def old(path, folder):
    import app_gui as A
    import draftfigs as DF
    st, eid, pics = _reviewed(folder)
    if not pics:
        return []
    versions = []
    for pid, (p, _good) in pics.items():
        for v in p["versions"]:
            try:
                versions.append(((pid, v["n"]), st.picture_path(eid, v["file"]), v["file"]))
            except ValueError:
                diag.swallowed()
    out, known = [], {}
    with zipfile.ZipFile(path) as z:
        names, part = set(z.namelist()), "word/document.xml"
        body, rels = A._xml(z, part), A.zip_rels(z, part)
        for k, blip in enumerate(_blips(body)):
            rid = blip.get(f"{{{_R}}}embed")
            if rid not in rels or rels[rid][2] or rels[rid][1] not in names:
                continue
            target = rels[rid][1]
            if posixpath.splitext(target)[1].lower() not in A.IMAGE_EXTS or z.getinfo(target).file_size > A.MAX_EMBEDDED_IMAGE_BYTES:
                continue
            if target not in known:
                known[target] = _match(z.read(target), versions)
            if known[target] is None:
                continue
            pid, n = known[target]
            p, good = pics[pid]
            v = next(x for x in p["versions"] if x["n"] == n)
            if n >= good["n"] or v["file"] == good["file"]:
                continue
            path_ = st.picture_path(eid, good["file"])
            size, was = _size(path_, good), _size(st.picture_path(eid, v["file"]), v)
            out.append({"name": DF._name(blip, A, k + 1, "Picture"), "k": k, "is": str(grnum.no(p, n)), "approved": str(grnum.no(p, good["n"])),
                        "how": G.strictest(good), "file": path_, "w": size[0], "h": size[1], "old_w": was[0], "old_h": was[1], "pid": pid})
    return out


def _size(path, v):
    if v.get("w") and v.get("h"):
        return v["w"], v["h"]
    looks = _version_looks(path)
    return looks[:2] if looks else (0, 0)


# ------------------------------------------------------------------ the copy
def _word_file(path):
    """(bytes, ending) of the approved picture as Word takes it, or None."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    kind = grstore.picture_kind(data)
    if kind == "webp":
        from PIL import Image
        b = io.BytesIO()
        Image.open(io.BytesIO(data)).save(b, "PNG")
        return b.getvalue(), "png"
    return (data, kind) if kind in TYPES else None


def _part(parts, data, ext):
    """The picture as a part of the document: its relationship's id."""
    n = 1
    while f"word/media/approved{n}.{ext}" in parts:
        n += 1
    parts[f"word/media/approved{n}.{ext}"] = data
    at = "word/_rels/document.xml.rels"
    rels = etree.fromstring(parts[at])
    ids, k = {r.get("Id") for r in rels}, 1
    while f"rIdSKP{k}" in ids:
        k += 1
    r = etree.SubElement(rels, f"{{{_RELS}}}Relationship")
    r.set("Id", f"rIdSKP{k}"); r.set("Type", _IMAGE); r.set("Target", f"media/approved{n}.{ext}")
    parts[at] = etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True)
    ct = etree.fromstring(parts["[Content_Types].xml"])
    ns = etree.QName(ct).namespace
    if not any((d.get("Extension") or "").lower() == ext for d in ct.findall(f"{{{ns}}}Default")):
        d = etree.Element(f"{{{ns}}}Default")
        d.set("Extension", ext); d.set("ContentType", TYPES[ext])
        ct.insert(0, d)
        parts["[Content_Types].xml"] = etree.tostring(ct, xml_declaration=True, encoding="UTF-8", standalone=True)
    return f"rIdSKP{k}"


def another_shape(q):
    return bool(q["w"] and q["h"] and q["old_w"] and q["old_h"]) and abs(q["w"] / q["h"] * q["old_h"] / q["old_w"] - 1) > 0.01


def _fit(drawing, q):
    """The same width; the height follows the new picture's own shape, uncropped, when the shape is another."""
    if not another_shape(q):
        return
    ext = next(drawing.iter(f"{{{_WP}}}extent"), None)
    cropped = False
    for s in list(drawing.iter(f"{{{_A}}}srcRect")):
        cropped = cropped or any(int(s.get(x) or 0) for x in "ltrb")
        s.getparent().remove(s)
    for e in [ext] + [x for x in drawing.iter(f"{{{_A}}}ext") if x.get("cx")]:
        if e is not None:
            cx, cy = int(e.get("cx")), int(e.get("cy"))
            e.set("cy", str(round(cx * q["h"] / q["w"] if cropped else cy * (q["h"] / q["w"]) / (q["old_h"] / q["old_w"]))))


def _alone(drawing):
    """The run that holds the drawing and nothing else but its look: what else is in the run goes to runs beside it."""
    run = drawing.getparent()
    kids = [x for x in run if x.tag != f"{{{_W}}}rPr"]
    look, i = run.find(f"{{{_W}}}rPr"), kids.index(drawing)
    for side, rest in (("before", kids[:i]), ("after", kids[i + 1:])):
        if not rest:
            continue
        r = etree.Element(f"{{{_W}}}r")
        if look is not None:
            r.append(copy.deepcopy(look))
        r.extend(rest)
        run.addprevious(r) if side == "before" else run.addnext(r)
    return run


def _outside(p):
    """The paragraph a comment can stand on: Word takes none inside a text box."""
    box = [a for a in p.iterancestors() if a.tag == f"{{{_W}}}txbxContent"]
    return next(box[-1].iterancestors(f"{{{_W}}}p"), p) if box else p


def swap(root, parts, pics, ids, author, when):
    import acrfix as F
    blips, out, made = _blips(root.find(f"{{{_W}}}body")), [], {}
    used = [int(d.get("id")) for d in root.iter(f"{{{_WP}}}docPr") if (d.get("id") or "").isdigit()]
    for q in pics:
        blip = blips[q["k"]]
        p = next(blip.iterancestors(f"{{{_W}}}p"))
        at = _outside(p)
        drawing = next(blip.iterancestors(f"{{{_W}}}drawing"), None)
        plain = drawing is not None and at is p and drawing.getparent().tag == f"{{{_W}}}r" and len(list(drawing.iter(f"{{{_A}}}blip"))) == 1
        if plain and q["file"] not in made:
            got = _word_file(q["file"])
            made[q["file"]] = _part(parts, *got) if got else None
        if not plain or made[q["file"]] is None:
            out.append((at, False, q))
            continue
        run = _alone(drawing)
        fresh = copy.deepcopy(run)
        b = next(fresh.iter(f"{{{_A}}}blip"))
        b.set(f"{{{_R}}}embed", made[q["file"]])
        b.attrib.pop(f"{{{_R}}}link", None)
        for x in b.findall(f"{{{_A}}}extLst"):            # a drawing kept beside the old picture is the old one
            b.remove(x)
        for d in fresh.iter(f"{{{_WP}}}docPr"):
            used.append(max(used, default=0) + 1)
            d.set("id", str(used[-1]))
        for d in fresh.iter(f"{{{_WP}}}inline", f"{{{_WP}}}anchor"):
            for a in [a for a in d.attrib if etree.QName(a).localname in ("anchorId", "editId")]:
                del d.attrib[a]
        _fit(fresh.find(f"{{{_W}}}drawing"), q)
        ins = F._mark("ins", ids, author, when)
        ins.append(fresh)
        F._outer(run).addnext(ins)
        gone = F._mark("del", ids, author, when)
        run.addprevious(gone)
        gone.append(run)
        out.append((at, True, q))
    return out


def said(q, done):
    head = f"{q['name']} {'was' if done else 'is'} version {q['is']} in this draft. Version {q['approved']} is approved ({q['how']}). "
    if not done:
        return head + "It could not be swapped here: put the approved picture in by hand, from Graphics Review."
    return head + "The approved picture is in its place at the same width." + (" Its shape is another, so its height changed." if another_shape(q) else "")
