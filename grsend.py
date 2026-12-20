"""Send to Graphics Review (GS2, 4.266.0; open item 211, claude/stationkeeper-technical-editing-direction.md, "Graphics
spelling"; his card of 2026-12-20 16:16 MT: "Both: Word comment and Graphics Review").

The words Copy Review marked Misspelled in pictures are written as a Review Pack (.skrpack, the pack Graphics Review
opens with File > Open a Review Pack): one picture per graphic, each misspelled word boxed with a comment ("Spelling:
Telemtry > Telemetry"), drawn by "Stationkeeper spelling check". The pack is named for the effort and merges into the
Graphics Review effort of the same name, as any pack does. Ids are made from the picture and the word, so sending the
same words again adds nothing twice. Words stored in a chart or SmartArt have no picture to box: they are left out of
the pack (the edited copy's comment carries them).

write(effort, findings, path, when=None) -> {"path", "pictures", "marks", "left_out"}
pack_path(folder, effort, when=None) -> the pack's full name in folder
Standard library and Pillow only; nothing leaves the PC."""
import hashlib
import io
import json
import os
import zipfile

import grmodel as g
import grstore as GS

BY = "Stationkeeper spelling check"


def _id(*parts):
    return hashlib.sha1("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:12]


def effort_id(effort):
    """The Graphics Review effort id for a Stationkeeper effort: the same every time, so packs merge into one."""
    return "sk-" + hashlib.sha1((effort or "").strip().casefold().encode("utf-8")).hexdigest()[:16]


def pack_path(folder, effort, when=None):
    return os.path.join(folder, GS.pack_name(effort, BY, GS.now_stamp(when)))


def _picture_bytes(data):
    """(bytes Graphics Review shows, [w, h]) or (None, None): a picture of a kind it does not show is made a PNG."""
    if not data:
        return None, None
    kind = GS.picture_kind(data)
    size = GS.picture_size(data) if kind else [0, 0]
    if kind and size[0] and size[1]:
        return data, size
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        buf = io.BytesIO()
        im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB").save(buf, "PNG")
        return buf.getvalue(), [im.width, im.height]
    except Exception:  # noqa: BLE001  a drawing Pillow cannot open (EMF): left out
        return None, None


def note(f):
    word, right = f.get("hit") or f.get("word"), f.get("fix") if "fix" in f else f.get("suggest")
    return f"Spelling: {word}" + (f" > {right}" if right else "") + ". Fix it in the graphic's source file."


def write(effort, findings, path, when=None):
    """Writes the pack. findings: Copy Review's fig_spelling findings marked Misspelled."""
    eid = effort_id(effort)
    st = g.new_state(eid, effort)
    g.add_person(st, BY, "Author")
    pics, by_pic, left = {}, {}, []
    for f in findings:
        data, size = _picture_bytes(f.get("data"))
        if data is None or not f.get("boxes"):
            left.append(f)
            continue
        name = GS.fingerprint_name(data)
        if name not in by_pic:
            pid = _id("pic", eid, name)
            st["pics"].append({"id": pid, "name": f.get("figure") or "Figure", "by": BY, "at": g.now(),
                               "versions": [g._version(1, f.get("figure") or "Figure", name, size[0], size[1], BY)]})
            by_pic[name] = pid
            pics[name] = data
        pid = by_pic[name]
        for b in f["boxes"]:                                # the boxes are in the picture's own pixels
            x0, y0, x1, y1 = (float(v) for v in b)
            geom = [x0 - 4, y0 - 4, (x1 - x0) + 8, (y1 - y0) + 8]
            mid = g.add_mark(st, pid, 1, "box", geom, BY, note=note(f))
            m = g.mark(st, pid, 1, mid)
            m["id"] = _id("mark", pid, f.get("hit"), *[round(v) for v in b])
            for c in m["comments"]:
                c["id"] = _id("comment", m["id"])
    head = {"kind": GS.PACK_KIND, "format": GS.PACK_FORMAT, "effort": {"id": eid, "name": effort}, "from": BY,
            "role": "Author", "at": g.now(), "state": g.pack_state(st)}
    tmp = path + ".saving"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("pack.json", json.dumps(head, ensure_ascii=False))
        for name, data in sorted(pics.items()):
            z.writestr("pictures/" + name, data, zipfile.ZIP_STORED)
    os.replace(tmp, path)
    return {"path": path, "pictures": len(pics), "marks": sum(len(v["marks"]) for p in st["pics"] for v in p["versions"]),
            "left_out": len(left)}
