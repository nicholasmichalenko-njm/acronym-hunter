"""The Word template a template set makes (4.335.0, TS-4 of claude/stationkeeper-template-sets-direction.md; his words of
2026-12-22: "each set is essentially the recipe for the template we p produce for the effort"). A Global set makes one
.dotx; an effort's or program's own set makes one for each volume. What goes in is the set: its formatting, every style
on its Styles page and every Quick Part. Where Formatting and a style both say something, Formatting holds, so a value
the customer requires is in the template.

    plan(place, M, info)          [(the template's name, the standard it is made from)]
    state(place, plan)            {"state": NEW | CURRENT | CHANGED, "files": [path], "at"}
    make(place, folder, plan)     writes them; returns the paths
    from_word(config_dir, name, for_, path)   a new Global set with what a Word template of yours holds

What was made last is kept on this PC for a Global set (<config>\\templates_made.json, key "set|<id>") and in the
effort's settings for its own. Checking needs no template made: the macros read the set itself (effortdata, teamlib).
Rules only (No AI); nothing leaves the PC."""
import copy, datetime, hashlib, json, os

import effortset as ES
import prodrules as PRL
import setvalues as SV

NEW, CURRENT, CHANGED = "Not made yet", "Up to date", "The set changed since this was made"
KEY = "set_template"                       # in the effort's settings: {"fp", "files", "at"}
WORD = (".dotx", ".docx", ".dotm", ".docm")


# ------------------------------------------------------------------ what it is made from
def _whole(std, config_dir):
    """The standard with everything the set holds in it (templatesets), unless the profile picks its own sets."""
    import templatesets as TSET
    std = copy.deepcopy(std)
    std["_parts_dir"] = os.path.join(ES.base(config_dir), "production_parts")
    if not TSET.used(std):
        std[TSET.KEY] = {"every": True}
    return std


def plan(place, M=None, info=None):
    """One row a Word template: an effort's volumes as its response structure has them, one for the effort without a
    structure, one for a Global set."""
    cfg = place.config_dir
    with place.here():
        if place.ws is None:
            return [(place.entry().get("name") or "Template Set", _whole(PRL.load(cfg)["company"], cfg))]
        if M is None or not getattr(M, "outline", None):
            return [(place.name or "Effort", _whole(PRL.for_effort(cfg, place.ws), cfg))]
        import setuptemplate as ST
        return [(p["template_name"], _whole(p["std"], cfg)) for p in ST.plan(M, cfg, place.ws, place.name, info or {})]


def _sha(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return ""


def fingerprint(place, rows):
    """What the templates are made from, as one short value: each one's name and formatting, its page and Quick Part
    files, and the set's styles and Quick Parts."""
    import templatelib as TL
    keys = ("style_defs", "styles", "table_styles", "row_types", "table_types", "quick_parts", "page_parts", "heading_numbering", "list_numbering",
            "captions", "page_setups", "pagination", "theme", "variables", "hf_layouts", "toc", "sections", "sets", "response_type")
    blob = []
    for name, std in rows:
        files = {str(v) for v in (std.get("page_parts") or {}).values() if v} | \
                {str(e.get("file")) for e in (std.get("quick_parts") or {}).get("entries") or [] if e.get("file")}
        blob.append([name, {k: std.get(k) for k in keys}, sorted((f, _sha(os.path.join(std["_parts_dir"], f))) for f in files)])
    with place.here():
        lib = TL.Library(place.config_dir)
        held = sorted((i["kind"], i["id"], str(i.get("hash") or "")) for i in lib.items if i["kind"] in ("style", "quickpart"))
        held += lib.placed()
    return hashlib.sha256(json.dumps([blob, held], sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ made, and whether it still is the set
def _record(place):
    if place.ws is not None:
        r = place.ws.get(KEY, None)
    else:
        import templatesboard as TB
        r = TB.made(place.config_dir).get("set|" + place.sid)
    return r if isinstance(r, dict) else {}


def _keep(place, rec):
    if place.ws is not None:
        place.ws.set(KEY, rec)
        return
    import templatesboard as TB
    d = TB.made(place.config_dir)
    d["set|" + place.sid] = rec
    TB._save_made(place.config_dir, d)


def state(place, rows):
    rec = _record(place)
    if not rec:
        return {"state": NEW, "files": [], "at": ""}
    st = CURRENT if rec.get("fp") == fingerprint(place, rows) else CHANGED
    return {"state": st, "files": [str(p) for p in rec.get("files") or []], "at": str(rec.get("at") or "")}


def make(place, folder, rows, word=None, when=None):
    """Every template of the set into the folder, each a new version under its name; one made before stays. Returns the
    paths. Nothing is remembered as made unless all of them are."""
    import prodtemplate as PT
    import templatereg as TR
    cfg, fp, jobs = place.config_dir, fingerprint(place, rows), []
    with place.here():
        for name, std in rows:
            std = PRL.engine_ready(copy.deepcopy(std))
            name = TR.clean_name(name) or "Template"
            ver = TR.next_version(cfg, name)
            std["_template_name"], std["_template_version"] = name, ver
            std["_standard"] = place.name if place.ws is not None else place.entry().get("name") or ""
            std["name"] = f"{name} v{ver}"
            job = PT.make(std, folder, "", word=word, when=when, parts_dir=std["_parts_dir"])
            jobs.append((name, ver, job.copy))
    for name, ver, path in jobs:
        try:
            TR.record(cfg, name, ver, path, standard=place.name or place.entry().get("name") or "")
        except Exception:  # noqa: BLE001  the list of versions is a convenience; the template is made
            import diag
            diag.swallowed()
    files = [p for _n, _v, p in jobs]
    _keep(place, {"fp": fp, "files": files, "at": (when or datetime.datetime.now()).isoformat(timespec="minutes")})
    return files


# ------------------------------------------------------------------ a set from a Word template
def from_word(config_dir, name, for_, path):
    """A new Global set that starts as the Global set for its kind of work and takes everything the Word file holds: its
    formatting, headers and footers, covers, tables, numbering, styles and Quick Parts. The file is only read. Returns
    (the set, {"styles", "parts"}). ValueError with a sentence when the name or the file cannot be used; then nothing is
    made."""
    import globalsets as GSS
    import partlib as PT
    import prodlearn as PL
    import stylepull as SP
    import templatelib as TL
    fn = os.path.basename(path or "")
    if os.path.splitext(fn)[1].lower() not in WORD or not os.path.isfile(path):
        raise ValueError("Pick a Word template or document.")
    why = GSS.name_problem(config_dir, name)
    if why:
        raise ValueError(why)
    src = GSS.PROGRAMS if for_ == "programs" and GSS.get(config_dir, GSS.PROGRAMS) else GSS.FIRST
    with ES.as_set(src):
        got = PL.learn(path, PRL.engine_ready(copy.deepcopy(PRL.load(config_dir)["company"])))
    if got.error or not got.areas:
        raise ValueError(f"{fn} could not be read as a Word file.")
    styles = SP.read(path)
    s = GSS.new(config_dir, name, for_, src)
    try:
        with ES.as_set(s["id"]):
            pdir = os.path.join(ES.base(config_dir), "production_parts")
            data = PRL.load(config_dir)
            got = PL.learn(path, PRL.engine_ready(copy.deepcopy(data["company"])), parts_dir=pdir)    # its cover pages into the set
            layer = got.layer([k for k in got.areas if k != "table_styles"])     # his rule 2026-12-23: a table's design is a Quick Part, never a Word table style
            for t in (layer.get("table_types") or {}).values():
                t.pop("word_style", None)
            defs = dict(data["company"].get("style_defs") or {}, **(layer.get("style_defs") or {}))
            data["company"] = PRL.merge(data["company"], layer)
            data["company"]["style_defs"] = defs
            PRL.save(config_dir, data)
            lib = TL.Library(config_dir)
            rows = [r for r in SP.judge(lib, styles) if r["group"] != "builtin"]
            for r in rows:
                r.update(keep=True, choice="replace" if r.get("differs") else "")
            SP.bring(lib, rows, path, mode="replace")
            parts = PT.look(path, lib)
            for p in parts["pages"]:
                p["keep"] = False                              # its cover is in the formatting; the body is not a part
            _d, items = PT.keep(config_dir, lib, parts)
        GSS.keep_from(config_dir, s["id"], GSS._copied(config_dir, src, SV.of_set(config_dir, s["id"])))
        GSS._dirty(config_dir, s["id"])
    except Exception as e:
        GSS.remove(config_dir, s["id"])
        import diag
        diag.swallowed()
        raise ValueError(f"{fn} could not be brought in ({type(e).__name__}). No set was made.") from e
    return GSS.get(config_dir, s["id"]), {"styles": len(rows), "parts": len(items)}
