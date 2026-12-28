"""The customer's amendments and the signed form of each (4.361.0; G1 of the pressure test, scenario W13). Submission Check named
none and could not say that nobody had signed one. Now each document of the type Amendment is named by its number, its signed
form is offered on Deliverables as a file we submit, and the report says which forms are not here. The app looks for a file,
never for a signature: a person looks for that. Rules only (No AI); reads only.

held(lib) -> [{"name", "no", "doc"}]; offers(lib) -> rows for deliverables.suggestions; states(rec, lib, folder) ->
[{"name", "here", "said"}], an amendment somebody marked Not ours left out (folder: the PDFs to upload)"""
import os, re

_NO = re.compile(r"(?<![a-z])(?:amend(?:ment)?s?|amd|mod(?:ification)?)[\s_.\-]*(?:no\.?|number|#)?[\s_.\-]*([a-z]?\d{1,5})(?!\d)", re.I)


def number(text):
    m = _NO.search(text or "")
    return m.group(1).upper() if m else ""


def _same(a, b):
    return bool(a) and bool(b) and a.lstrip("0") == b.lstrip("0")


def held(lib):
    out = []
    for d in (lib.docs if lib is not None else ()):
        if d.get("type") != "Amendment":
            continue
        no = next((n for n in map(number, [d.get("name", "")] + [v.get("file", "") for v in d.get("versions") or []]) if n), "")
        if not any(_same(no, x["no"]) for x in out):
            out.append({"name": f"Amendment {no}" if no else d.get("name") or "Amendment", "no": no, "doc": d})
    return sorted(out, key=lambda a: (not a["no"], int(re.sub(r"\D", "", a["no"]) or 0), a["name"]))


def offers(lib):
    return [{"key": f"Amendment | {a['name']}", "kind": "Deliverable", "subject": f"{a['name']}, signed", "value": "", "add_as": "Attachment",
             "doc": ((a["doc"].get("versions") or [{}])[-1]).get("file") or a["doc"].get("name", ""), "version": ((a["doc"].get("versions") or [{}])[-1]).get("label", ""), "history": []} for a in held(lib)]


def _file_of(rec, lib, a, key, folder):
    import delivnext as DN, deliverables as DL
    for d in DL.items(rec) if rec is not None else ():
        if d.get("req_key") == key or _same(number(d.get("name")), a["no"]):
            p = DN._latest_path(lib, d.get("our_doc"))[1] or d.get("file") or ""
            if p and os.path.isfile(p):
                return p
    try:
        return next((os.path.join(folder, f) for f in sorted(os.listdir(folder)) if _same(number(f), a["no"])), "") if folder else ""
    except OSError:
        return ""


def states(rec, lib, folder=""):
    gone, out = set(rec.data.get("deliv_dismissed", [])) if rec is not None else set(), []
    for a, r in zip(held(lib), offers(lib)):
        if r["key"] in gone:
            continue
        p = _file_of(rec, lib, a, r["key"], folder)
        out.append({"name": a["name"], "here": bool(p), "said": f"{a['name']}: {os.path.basename(p)} is here. Look for the signature." if p
                    else f"{a['name']}: the signed form is missing."})
    return out
