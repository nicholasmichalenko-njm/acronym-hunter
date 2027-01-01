"""Effort data for Stationkeeper Macros (4.9.0; contract claude/stationkeeper-effort-data-contract-v1.md; decisions in
claude/stationkeeper-effort-data-evaluation-2026-11-10.md).

The app publishes a read-only snapshot of the effort's rules into the effort folder, and the Word macros read it:

    <effort folder>\\Stationkeeper Data\\
        manifest.json                 written last, every publish
        rules\\rules.json              manifest_revision = the manifest's revision
        rules\\effort-data.schema.json the JSON Schema rules.json follows (shipped with the app)
        templates\\effort.dotx         the effort's template: styles, table looks, Quick Parts; no macros
        designs\\designs.json          the Quick Parts, the table designs and the numbering rules (4.343.0; partdata.py)
        dictionaries\\effort.dic       the team's custom dictionaries and the effort's acronyms, UTF-16 LE with a BOM
        README.txt

How (decided 19:30): a publisher on the app's 3-second timer works out each part's inputs and writes only the parts
that changed, within seconds of the change, and publishes the first snapshot when an effort without one opens. Each
part is written under a .tmp name and renamed (retried while a reader or OneDrive holds it); the manifest last. The
revision only goes up. The effort has a stable id. The template is rebuilt whenever its styles, table looks or Quick
Parts change, so the macros never read a stale one. Warning times are fixed at 24 hours (Aging) and 72 (Stale). The app
is the only writer, and everything is written inside the effort folder. Rules only (No AI); nothing leaves the PC."""
import datetime, myname, hashlib, json, os, platform, shutil, tempfile, threading, time, uuid

import diag

CONTRACT = "stationkeeper.effort-data"
SCHEMA_VERSION = "1.0"
FOLDER = "Stationkeeper Data"
FRESHNESS = {"warn_after_hours": 24, "stale_after_hours": 72}
SCHEMA_FILE = "effort-data.schema.json"
README = ("Written by Stationkeeper. Do not edit. Edit the effort in Stationkeeper.\r\n\r\nStationkeeper Macros reads these "
          "files: manifest.json says which revision is here and each part's size and fingerprint.\r\n")
KEEP_ON_CLEAR = "Bold, Italic, Superscript, Subscript"


def folder(effort_path):
    return os.path.join(os.path.dirname(os.path.abspath(effort_path)), FOLDER)


def schema_path():
    """The schema shipped with the app (beside this module; bundled by Stationkeeper.spec)."""
    import sys
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "effortdata", SCHEMA_FILE)


def effort_id(ws):
    """The effort's stable id, made once and kept with the effort (the app keys efforts by name)."""
    i = ws.get("effort_id") if ws is not None else ""
    if not i and ws is not None:
        i = uuid.uuid4().hex
        ws.set("effort_id", i)
    return i or ""


# ------------------------------------------------------------------ rules.json
def _caption(std, label):
    return next((c for c in std.get("captions") or [] if c.get("label") == label and c.get("part", "body") == "body"), {})


def _page_limits(ws, effort_path, rows=None, config_dir=None):
    """Each page limit, with the pages it leaves out (4.301.0, PL-1)."""
    out = []
    try:
        import pagefit as PF
        import partplan as PP
        ticks, plans = ws.get("final_exclude") or {}, PP.for_effort(config_dir, ws)
        import formatread as FT
        import subreq as SR
        for r in SR.holding(__import__("ruleguard").shred_rows(ws) if rows is None else rows):    # 4.303.0: confirmed only
            if r.get("kind") == "Page limit" and not FT.inside(r.get("subject")):
                n = next((int(t) for t in str(r.get("value", "")).split() if t.isdigit()), None)
                if n:
                    subj = str(r.get("subject") or "")
                    out.append({"heading": subj, "max_pages": n, **PF.counts(subj, ticks, plans)})
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return out


def _acronyms(effort_path):
    """(in the list with a definition, not a term) from the effort's acronym list."""
    import effort as E
    keep, ignore = [], []
    try:
        lst = __import__("programdocs").merged(effort_path)     # 4.295.0 (PB-B): a program's documents, read as one
        for t in lst.order:
            row = lst.rows.get(t) or {}
            st = row.get("Status") or E.IN
            if st == E.NOT:
                ignore.append({"text": t})
            elif (row.get("Definition") or "").strip():
                keep.append({"acronym": t, "definition": row["Definition"].strip()})
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return keep, ignore


def rules(config_dir, ws, effort_path, std=None, effort_name=""):
    """The rules the macros read, from the effort's standard, phrases, acronym list and page limits."""
    import banned as B
    import prodrules as PRL
    std = std if std is not None else PRL.for_effort(config_dir, ws)
    tcap, fcap = _caption(std, "Table"), _caption(std, "Figure")
    tts = std.get("table_types") or {}
    rows = std.get("row_types") or {}
    shred = __import__("subreq").holding(__import__("ruleguard").shred_rows(ws))     # 4.303.0 (SF-1): a rule only read never reaches the macros
    limits = _page_limits(ws, effort_path, shred, config_dir)
    out = {"schema_version": SCHEMA_VERSION, "manifest_revision": 0,
           "settings": {"StylePrefix": "", "CaptionStyle": tcap.get("style") or "Caption",
                        "CaptionInFirstRow": (std.get("checks") or {}).get("table_caption_position") == "first row",
                        "KeepOnClear": KEEP_ON_CLEAR, "CheckTablesForDirectFormatting": True,
                        "TableWidthPercent": int((tts.get("std") or {}).get("width_pct") or 100),
                        "TableCaptionPosition": (tcap.get("position") or "above").capitalize(),
                        "FigureCaptionPosition": (fcap.get("position") or "below").capitalize(),
                        "TableLabel": tcap.get("label") or "Table", "FigureLabel": fcap.get("label") or "Figure",
                        "MaxKeepWithNextChain": 8, "PageLimitTotal": sum(x["max_pages"] for x in limits) or None}}
    allowed = list((std.get("styles") or {}).get("allowed") or []) or sorted((std.get("style_defs") or {}).keys())
    if allowed:
        out["allowed_styles"] = [{"style": s, "required": False, "notes": ""} for s in allowed]
    tt = []
    for _k, t in tts.items():
        roles = t.get("roles") or []
        hdr, body, note = rows.get("header") or {}, rows.get("body") or {}, rows.get("note") or {}
        tt.append({"type": t.get("name") or _k, "table_style": "", "header_row_repeats": bool(hdr.get("repeat", True)),
                   "rows_may_break_across_pages": False, "width_percent": int(t.get("width_pct") or 100),
                   "header_row_style": hdr.get("tag_style") or "", "body_style": body.get("tag_style") or "",
                   "notes_row_style": note.get("tag_style") or "", "has_notes_row": "note" in roles,
                   "cell_padding": (t.get("cell_margins") or {}).get("left")})
    if tt:
        out["table_types"] = tt
    ph, bp = [], []
    for r in B.load():
        if r.get("Why") == "Placeholder left in":
            ph.append({"text": r["Phrase"].rstrip("*")})
        else:
            bp.append({"phrase": r["Phrase"].rstrip("*"), "replacement": r.get("Use instead") or "", "rule_id": "",
                       "reason": r.get("Why") or r.get("Level") or "", "match_case": False, "whole_word": not r["Phrase"].endswith("*")})
    out["placeholders"], out["banned_phrases"] = ph, bp
    fonts = sorted({f for sc in (std.get("fonts") or {}).values() for f in ((sc or {}).get("fonts") or [])})
    if fonts:
        out["fonts"] = [{"font": f, "allowed": True} for f in fonts]
    acr, ign = _acronyms(effort_path)
    out["acronyms"], out["ignore"] = acr, ign
    out.update(technical_edit(ws, {a["acronym"]: a["definition"] for a in acr}, config_dir))
    out["right_forms"] = right_forms(ws)                                     # 4.249.0 (M-TF)
    import techsheet as TS                                     # 4.382.0 (NC-1): the people the effort names, and the names kept as right
    s = TS.sheet(ws)
    out["people"] = __import__("peoplenames").rows(config_dir, ws, effort_name)
    out["names_right"] = [{"name": x["name"]} for x in s["names_right"]]
    out["settings"]["NamesTakenIn"] = s["names_at"]
    import ruleset as RS                                       # RU1 (4.243.0): the values on Rules (his Q5 and Q6 the default)
    vals = RS.writing_values(config_dir, ws)
    out["settings"].update(NumberedPartsCapitalized=vals.get("numbered_parts") != "Lower case",
                           PercentStyle=vals.get("percent") or "%", LongSentenceWords=int(vals.get("long_sentence") or 25))
    import pagefit as PF                                        # 4.301.0 (PL-1): what the Page Limit window in Word reads
    out["page_fit"] = PF.fit_rows(config_dir, shred)
    if limits:
        out["page_limits"] = limits
        out["page_budgets"] = PF.budgets(ws)
    RS.refresh_effort(ws)
    out["rules"] = RS.for_macros(config_dir, ws)                # RU4 (4.246.0): the rules in use, as the Rules tab has them
    out["settings"]["RulesFrom"] = "This effort"
    return out


def technical_edit(ws, acronyms, config_dir=None):
    """4.229.0 (TE1 of claude/stationkeeper-technical-editing-direction.md, "one list"): the effort's style sheet as the
    macros read it, one collection per sheet (Style Terms, Known Words, Edit Rules, Keep Together, Proper Nouns). A
    workbook sheet of the same name is the macros' fallback when no effort is linked."""
    import techedit as T
    import techsheet as TS
    s = TS.for_review(config_dir, ws) if config_dir else TS.sheet(ws)   # RU1: every rule not in force is off
    keep = [{"text": k["text"], "kind": k["kind"]} for k in s["keep"]]
    have = {k["text"].casefold() for k in keep}
    keep += [{"text": t, "kind": "Acronym"} for t in TS.acronym_keeps(acronyms) if t.casefold() not in have]
    return {"style_terms": [{"written": a, "write": b} for a, b in sorted(s["terms"].items())],
            "known_words": [{"word": w} for w in sorted(s["words"], key=str.casefold)],
            "edit_rules": [{"rule": r["id"], "finds": r["finds"], "on": r["id"] not in s["off"]} for r in T.rules()],
            "keep_together": keep,
            "proper_nouns": [{"word": w, "source": f} for w, f in sorted(TS.proper_nouns(s, acronyms).items(), key=lambda x: x[0].casefold())]}


def right_forms(ws):
    """4.249.0 (M-TF of claude/stationkeeper-acronyms-direction.md): the effort's Wall of Truth right forms for the Word
    macro that comments each Never write form in a draft (his card of 2026-12-17, "Yes, a comment on each"). Each Term
    or Name truth with wrong forms: write (the right form), never (its wrong forms, comma-separated), kind."""
    out = []
    try:
        import acrwrong as WR
        import effortrec as R
        import walloftruth as WT
        if ws is None or not getattr(ws, "root", None):
            return out
        kinds = {t["value"]: t.get("kind") for t in WT.items(R.Record(ws.root))}
        for right, wrongs in WR.rules(R.Record(ws.root)):
            out.append({"write": right, "never": ", ".join(wrongs), "kind": kinds.get(right) or "Term"})
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return sorted(out, key=lambda x: x["write"].casefold())


def dictionary_words(config_dir, effort_path, ws=None):
    """The team's custom dictionaries and the effort's acronyms (in the list), one word each, sorted. 4.229.0: and the
    words the effort's style sheet knows."""
    import customdict as CD
    import techsheet as TS
    words = set(TS.sheet(ws)["words"]) if ws is not None else set()
    try:
        for d in CD.Store(config_dir).dicts:
            words.update(d.get("words") or [])
    except Exception:  # noqa: BLE001
        diag.swallowed()
    acr, _ign = _acronyms(effort_path)
    words.update(a["acronym"] for a in acr)
    return CD.sort_words(sorted(w for w in words if w))


def whole(config_dir, std):
    """4.343.0 (QP-4): the standard with every style and Quick Part the effort's templates get, as Make Template has it."""
    if "_whole" in std:
        return std
    try:
        import settemplate as SET
        return dict(SET._whole(std, config_dir), _whole=True)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return std


def _held(config_dir, std):
    """The library's styles and Quick Parts a template made from the standard holds, with their names and menus now."""
    import templatelib as TL
    import templatesets as TSET
    if not config_dir or not TSET.used(std):
        return []
    lib = TL.Library(config_dir)
    return sorted((i["kind"], i["id"], str(i.get("hash") or "")) for i in lib.items if i["kind"] in ("style", "quickpart")) + lib.placed()


def template_inputs(std, config_dir=None):
    """What the effort's template is built from: its styles, table looks and types, Quick Parts and page parts (with
    their files' fingerprints)."""
    keys = ("style_defs", "styles", "table_styles", "row_types", "table_types", "quick_parts", "page_parts", "heading_numbering",
            "list_numbering", "captions", "page_setups", "pagination", "theme", "variables")
    blob = {k: std.get(k) for k in keys}
    held = _held(config_dir, std)
    if held:
        blob["held"], blob["sets"] = held, std.get("sets")
    pdir = std.get("_parts_dir") or ""
    files = sorted({str(e.get("file") or "") for e in (std.get("quick_parts") or {}).get("entries") or []} |
                   {str(v) for v in (std.get("page_parts") or {}).values()})
    for f in files:
        p = os.path.join(pdir, f) if f and pdir else ""
        try:
            st = os.stat(p)
            blob["file:" + f] = [st.st_size, int(st.st_mtime)]
        except OSError:
            pass
    return hashlib.sha256(json.dumps(blob, sort_keys=True, default=str).encode()).hexdigest()


def build_template(std, out_path):
    """The effort's .dotx (no Word; no macros), written to out_path. Returns out_path, or "" when it cannot be made."""
    import prodtemplate as PT
    work = tempfile.mkdtemp(prefix="sk_effdata_")
    try:
        job = PT.make(dict(std), work)
        shutil.copyfile(job.copy, out_path)
        return out_path
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return ""
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _designs_hash(ws, std):
    import partdata
    return hashlib.sha256(json.dumps([1, partdata.template_names(ws), partdata.captions(std), partdata.page_numbers(std), partdata.references_print(ws),
                                       __import__("pagefit").sections(ws)],
                                     sort_keys=True, default=str).encode()).hexdigest()


def _entries(config_dir, std):
    import templatesets as TSET
    return ((TSET.apply(std, config_dir=config_dir) if TSET.used(std) else std).get("quick_parts") or {}).get("entries") or []


# ------------------------------------------------------------------ writing
def _replace(tmp, target, tries=5):
    """os.replace, retried with backoff while a reader or OneDrive holds the target (about 2 seconds in all)."""
    for k in range(tries):
        try:
            os.replace(tmp, target)
            return True
        except PermissionError:
            time.sleep(0.1 * (2 ** k))
    os.replace(tmp, target)
    return True


def _read(path):
    """The file's bytes, the handle closed at once (Windows will not replace a file that is open)."""
    with open(path, "rb") as f:
        return f.read()


def _write(path, data):
    """Write bytes under <name>.tmp beside the target, flushed and closed, then rename."""
    __import__("workspace").make_folder(os.path.dirname(path))
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    _replace(tmp, path)
    return path


def _part(key, rel, fmt, data, rev):
    return {"key": key, "path": rel, "format": fmt, "part_revision": rev, "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def cui_of(ws):
    """4.10.0: the manifest's cui follows the effort's marking (Settings > This effort). Not CUI and Proprietary say
    false; CUI, any other marking and no marking at all say true (unknown is treated as CUI)."""
    try:
        import branding as BR
        import effortrec as ER
        mark = " ".join(str(BR.identity(ER.Record(ws.root)).get("sensitivity") or "").split())
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return True
    return mark not in (BR.NOT_CUI, BR.PROPRIETARY)


def read_manifest(effort_path):
    try:
        with open(os.path.join(folder(effort_path), "manifest.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def publish(config_dir, ws, effort_path, effort_name, app_version="", force=False, std=None, info=None, state_out=None):
    """Publish what changed. Returns {"revision", "written": [part keys]} or None when nothing changed. With state_out (a
    dict), the publisher's state goes there instead of into the workspace: a background run hands it to the window."""
    import effortset as ES
    if os.path.isdir(ES.set_dir(ws.root)):                     # 4.343.0: the effort's own set, whatever the window has in view
        with ES.as_effort(ws.root):
            return _publish(config_dir, ws, effort_path, effort_name, app_version, force, std, info, state_out)
    return _publish(config_dir, ws, effort_path, effort_name, app_version, force, std, info, state_out)


def _publish(config_dir, ws, effort_path, effort_name, app_version, force, std, info, state_out):
    import customdict as CD
    import prodrules as PRL
    std = std if std is not None else PRL.for_effort(config_dir, ws)
    base = folder(effort_path)
    st = dict(ws.get("effort_data") or {})
    man = read_manifest(effort_path)
    have = bool(man)
    r = rules(config_dir, ws, effort_path, std, effort_name)
    rhash = hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()
    words = dictionary_words(config_dir, effort_path, ws)
    dhash = hashlib.sha256("\n".join(words).encode()).hexdigest()
    std_all = whole(config_dir, std)
    thash = template_inputs(std_all, config_dir)
    parts_state = dict(st.get("parts") or {})
    info = dict(info or {})
    if "cui" not in info:
        info["cui"] = cui_of(ws)
    cui = bool(info["cui"])
    xhash = _designs_hash(ws, std)
    changed = {"designs": xhash != (parts_state.get("designs") or {}).get("hash"), "manifest": have and cui != bool(st.get("cui", True)),
               "rules": rhash != (parts_state.get("rules") or {}).get("hash"),
               "dictionary": bool(words) and dhash != (parts_state.get("dictionary") or {}).get("hash"),
               "template": thash != (parts_state.get("template") or {}).get("hash")}
    if have and not force and not any(changed.values()):
        return None
    rev = max(int(st.get("revision") or 0), int((man or {}).get("revision") or 0)) + 1
    written, parts, pending = [], [], []
    if changed["template"] or force or not os.path.isfile(os.path.join(base, "templates", "effort.dotx")):
        tmp_out = os.path.join(base, "templates", "effort.dotx.building")
        os.makedirs(os.path.dirname(tmp_out), exist_ok=True)
        if build_template(std_all, tmp_out):
            with open(tmp_out, "rb") as f:
                data = f.read()
            os.remove(tmp_out)
            try:
                _write(os.path.join(base, "templates", "effort.dotx"), data)
                parts_state["template"] = {"hash": thash, "part_revision": rev}
                written.append("template")
            except PermissionError:                    # Word has it open as a document's template: the rest goes now,
                diag.swallowed()                       # the template on a later try (the manifest keeps the old one)
                pending.append("template")
                try:
                    os.remove(os.path.join(base, "templates", "effort.dotx.tmp"))
                except OSError:
                    pass
    if "template" in written or (changed["designs"] and "template" not in pending):    # the designs go with the template they are read from
        tdot = os.path.join(base, "templates", "effort.dotx")
        try:
            import partdata
            data = json.dumps(partdata.build(tdot, std, ws, _entries(config_dir, std_all)), indent=1, ensure_ascii=False).encode("utf-8")
            _write(os.path.join(base, "designs", "designs.json"), data)
            parts_state["designs"] = {"hash": xhash, "part_revision": rev}
            written.append("designs")
        except Exception:  # noqa: BLE001  the macros go on with the designs they have
            diag.swallowed()
    if words and (changed["dictionary"] or force or not os.path.isfile(os.path.join(base, "dictionaries", "effort.dic"))):
        p = os.path.join(base, "dictionaries", "effort.dic")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        CD.write_dic(p + ".building", words)
        data = _read(p + ".building")
        os.remove(p + ".building")
        _write(p, data)
        parts_state["dictionary"] = {"hash": dhash, "part_revision": rev}
        written.append("dictionary")
    r["manifest_revision"] = rev                               # rules.json carries the manifest's revision, every time
    rdata = json.dumps(r, indent=1, ensure_ascii=False).encode("utf-8")
    _write(os.path.join(base, "rules", "rules.json"), rdata)
    parts_state["rules"] = {"hash": rhash, "part_revision": rev}
    written.append("rules")
    try:
        sp = schema_path()
        if os.path.isfile(sp):
            _write(os.path.join(base, "rules", SCHEMA_FILE), _read(sp))
    except OSError:
        diag.swallowed()
    if not os.path.isfile(os.path.join(base, "README.txt")):
        _write(os.path.join(base, "README.txt"), README.encode("utf-8"))
    parts.append(_part("rules", "rules/rules.json", "json", rdata, rev))
    for key, rel, fmt in (("template", "templates/effort.dotx", "dotx"), ("designs", "designs/designs.json", "json"),
                          ("dictionary", "dictionaries/effort.dic", "dic-utf16")):
        p = os.path.join(base, *rel.split("/"))
        if key in parts_state and os.path.isfile(p):
            parts.append(_part(key, rel, fmt, _read(p), int(parts_state[key].get("part_revision") or rev)))
    manifest = {"contract": CONTRACT, "schema_version": SCHEMA_VERSION, "min_reader_version": "1.0",
                "effort": {"id": effort_id(ws), "name": effort_name, "solicitation": info.get("solicitation", ""),
                           "cui": cui},
                "revision": rev, "published_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                "published_by": myname.who(), "writer": {"app": "Stationkeeper", "app_version": app_version,
                                                               "machine": platform.node()},
                "freshness": dict(FRESHNESS), "parts": parts}
    _write(os.path.join(base, "manifest.json"), json.dumps(manifest, indent=1, ensure_ascii=False).encode("utf-8"))
    st.update(revision=rev, parts=parts_state, published=manifest["published_utc"], cui=cui)
    if state_out is not None:
        state_out["state"] = st
    else:
        ws.set("effort_data", st)
    diag.activity("effort_data_published", n=len(written))
    return {"revision": rev, "written": written, "pending": pending}


def _library_index(w):
    import effortset as ES
    import templatelib as TL
    if os.path.isdir(ES.set_dir(w.ws.root)):
        with ES.as_effort(w.ws.root):
            return os.path.join(TL.folder(w.config_dir), "index.json")
    return os.path.join(TL.folder(w.config_dir), "index.json")


def _inputs_stamp(w):
    """The times and sizes of every file the snapshot is made from, and the effort's own formatting."""
    import app_gui as A
    import rulebook as RB
    paths = [w.effort_path, os.path.join(w.config_dir, "production_standards.json"), os.path.join(w.config_dir, "banned_words.csv"),
             os.path.join(A.CONFIG_DIR, "banned_words.csv"), os.path.join(w.config_dir, "custom_dictionaries.json"),
             os.path.join(w.ws.p("documents"), "index.json"), os.path.join(folder(w.effort_path), "manifest.json"),
             os.path.join(w.ws.root, "resume_check.json"), os.path.join(w.config_dir, "author_list.json"),     # 4.382.0 (NC-1): the names
             os.path.join(w.ws.root, "record.json"),                   # 4.249.0 (M-TF): the Wall of Truth's right forms
             os.path.join(w.ws.p("documents"), "register.json"), RB._path(w.config_dir),   # 4.301.0 (PL-1): rules typed on Shred, the page-limited values
             _library_index(w),                                        # 4.343.0 (QP-4): a Quick Part changed, renamed or moved
             w.ws.get("compliance_path") or os.path.join(w.ws.root, "no matrix")]
    out = []
    for p in paths:
        try:
            s_ = os.stat(p)
            out.append((p, s_.st_size, s_.st_mtime_ns))
        except OSError:
            out.append((p, None, None))
    out.append(json.dumps([w.ws.get("prod_std") or {}, w.ws.get("final_exclude") or {}, w.ws.get("templates_used") or [],
                           w.ws.get("volume_templates") or {}, w.ws.get("set_template") or {},
                           w.ws.get("techedit_sheet") or {}], sort_keys=True, default=str))
    return tuple(out)


def tick(w):
    """The window's 3-second timer: publish what changed for the open effort, on a thread of its own (4.10.0: building
    the effort's template took seconds, which paused the window). Never stops the window."""
    job = getattr(w, "_effdata_job", None)
    if job is not None:
        if job["thread"].is_alive():
            return None
        w._effdata_job = None                                  # the run ended: its state is saved here, on the window's thread
        if job.get("state") is not None:
            try:
                job["ws"].set("effort_data", job["state"])
            except OSError:                                    # 4.353.3 (E9): the folder refuses it: made again in a minute
                diag.swallowed()
                w._effdata_retry = time.time() + 60
        res = job.get("res")
        if job.get("error") or (res and res.get("pending")):
            w._effdata_retry = time.time() + 60                # the template again in a minute (Word may hold it)
        return res
    if w.ws is None or not getattr(w, "effort_path", ""):
        return None
    if os.environ.get("AH_TEST") and not os.environ.get("SK_EFFORTDATA_TEST"):
        return None
    try:
        stamp = _inputs_stamp(w) + (cui_of(w.ws),)              # cheap: only when something it reads changed
        retry = getattr(w, "_effdata_retry", 0) and time.time() >= w._effdata_retry
        if stamp == getattr(w, "_effdata_stamp", None) and not retry:
            return None
        w._effdata_stamp, w._effdata_retry = stamp, 0
        info = (getattr(w, "efforts", None) or {}).get(w.effort_name) or {}
        effort_id(w.ws)                                        # set here, on the window's thread, before the run
        job = {"ws": w.ws}
        args = (w.config_dir, w.ws, w.effort_path, w.effort_name, getattr(w, "version", ""))
        kw = {"info": {"solicitation": info.get("solicitation", ""), "cui": cui_of(w.ws)}, "state_out": job}

        def run():
            try:
                job["res"] = publish(*args, **kw)
            except Exception:  # noqa: BLE001
                diag.swallowed()
                job["error"] = True
        job["thread"] = threading.Thread(target=run, name="effort-data", daemon=True)
        w._effdata_job = job
        job["thread"].start()
        return "started"
    except Exception:  # noqa: BLE001
        diag.swallowed()
        w._effdata_retry = time.time() + 60
        return None
