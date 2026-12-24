"""A Quick Part saved from a Word selection by the Stationkeeper Macros (QP-6, open item 269; decision 131 and Nicholas's
rule of 2026-12-20, "Can it be strictly about the effort lists maybe?"): it goes on the open effort's own Quick Parts and
never on the Global ones.

    parts_word.json   {"format": 1, "added": [{"name", "category", "kind", "replaces", "file", "document", "at"}]}
                      file: a Word file in the folder PARTS beside it. replaces: the part it takes the place of, as the
                      macros know it (partmark.short of its family); "" for a new one
take() is called by macrocapture for each capture not taken yet. A replaced part keeps its name, category and menu, and
every part set that had it gets the new version; the one before stays in its history. A new part goes where the effort's
template finds it: the part set in use, or the effort's own list. Nothing leaves the PC."""
import os
import shutil
import tempfile

PARTS = "Quick Parts from Word"
GALLERY = {"Header": "hdrs", "Footer": "ftrs", "Cover": "coverPg", "Marking": "docParts", "Table": "tbls", "Text": "docParts"}


def _find(lib, a):
    import partmark as PM
    want = str(a.get("replaces") or "").casefold()
    fams = {}
    for i in lib.shelf("quickpart"):
        fams[i.get("family") or i["id"]] = i
    fam = next((f for f in fams if want and PM.short(f) == want), None)
    if fam is None and want:                           # a part on the effort's own list is known by its name
        fam = next((f for f, i in fams.items() if want == PM.short(lib.base_of(i))), None)
    return lib.latest(fams[fam]["id"]) if fam else None


def _listed(company, name):
    return [e for e in (company.get("quick_parts") or {}).get("entries") or [] if (e.get("name") or "").casefold() == name.casefold()]


def _free(lib, company, name):
    names = {lib.base_of(i).casefold() for i in lib.shelf("quickpart")} | {(e.get("name") or "").casefold() for e in (company.get("quick_parts") or {}).get("entries") or []}
    out, n = name, 2
    while out.casefold() in names:
        out = f"{name} ({n})"; n += 1
    return out


def _use(config_dir, ws, lib, item, company):
    """A new part where the effort's template finds it."""
    import partlib as PL
    import prodrules as PRL
    import templatelib as TL
    import templatesets as TS
    rec = TS.recipe(PRL.for_effort(config_dir, ws))
    if rec.get("every"):
        return
    if rec["part_set"] and lib.kit(rec["part_set"]) is not None:
        PL.add_to_set(config_dir, lib, rec["part_set"], ["q:" + item["id"]])
        return
    TL.use_in_standard(lib, item["id"], company)


def take(config_dir, data_dir, ws, company, a, label=""):
    """One capture. Returns the part's name; "" when there is nothing to take; None when its file is not here yet."""
    work = tempfile.mkdtemp(prefix="sk_part_")
    try:
        return _take(config_dir, data_dir, ws, company, a, label, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _take(config_dir, data_dir, ws, company, a, label, work):
    import partedit as PE
    import parthistory as PH
    import partmark as PM
    import partvariant as PV
    import templatelib as TL
    name = " ".join(str(a.get("name") or "").split())[:80]
    fn = str(a.get("file") or "").replace("\\", "/").rsplit("/", 1)[-1]
    if not name or not fn.lower().endswith(".docx"):
        return ""
    path = os.path.join(data_dir, PARTS, fn)
    if not os.path.isfile(path):
        return None
    lib = TL.Library(config_dir)
    old = _find(lib, a)
    if old is not None:
        got = PV.load(*PV.source_of(lib, old))
        cat, gal = lib.menu_of(old)
        src, _why = PE.back(got, path, work, lib.base_of(old)) if got else PE.fresh(path, work, lib.base_of(old), cat, gal)
        if not src:
            return ""
        new, st = PV.keep_version(lib, old, src, label, name=None if got else lib.base_of(old))
        PH.changed(lib, old, new, st)
        if _listed(company, lib.base_of(old)):
            company["quick_parts"]["entries"] = [e for e in company["quick_parts"]["entries"] if e not in _listed(company, lib.base_of(old))]
            TL.use_in_standard(lib, new["id"], company)
        return lib.base_of(old)
    want = str(a.get("replaces") or "").casefold()
    own = next((e for e in (company.get("quick_parts") or {}).get("entries") or [] if want and PM.short(e.get("name") or "") == want), None)
    if own is not None:                                # on the effort's list and not in its library
        name, cat, gal = own["name"], own.get("category") or "", own.get("gallery") or ""
    else:
        name, cat, gal = _free(lib, company, name), " ".join(str(a.get("category") or "").split())[:80], GALLERY.get(str(a.get("kind") or ""), "")
    item = _keep(lib, path, work, name, cat, gal, str(a.get("document") or ""), label)
    if item is None:
        return ""
    if own is not None:
        company["quick_parts"]["entries"] = [x for x in company["quick_parts"]["entries"] if x is not own]
        TL.use_in_standard(lib, item["id"], company)
    else:
        _use(config_dir, ws, lib, item, company)
    return name


def _keep(lib, path, work, name, category, gallery, source, label):
    """A Word file as a new Quick Part in the library; None when it holds nothing."""
    import hashlib
    import partedit as PE
    import prodquickparts as QP
    src, _why = PE.fresh(path, work, name, category, gallery)
    if not src:
        return None
    e = QP.read(src)[0]
    with open(src, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()[:10]
    item, _st = lib.add("quickpart", name, {"entry": name, "category": e["category"] or "", "gallery": e["gallery"] or "", "source": lib.keep_file(src, os.path.basename(src)),
                                            "source_sha": sha, "description": ""}, source=source, summary=(e["text"] or "")[:120])
    item["label"] = label[:80]
    lib.save()
    return item


def add_new(config_dir, ws, lib, company, path, work, name, category, gallery, source="", label=""):
    """A Word file as a new Quick Part, where the open set's template finds it (4.347.0: fieldneeds). company: the standard
    being changed; the caller saves it. Returns its name, numbered when the name is taken."""
    name = _free(lib, company, name)
    item = _keep(lib, path, work, name, category, gallery, source, label)
    if item is None:
        return ""
    _use(config_dir, ws, lib, item, company)
    return name
