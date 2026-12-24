"""What the Customer Requires (4.305.0; step SF-3 of claude/stationkeeper-shred-one-menu-direction.md, "Shred feeds the
matrix and the formatting"): the customer's page limits and formatting rules, each with what the effort uses now, and
whether it is met. Shred's menu, the effort's Formatting page and the matrix's Formatting group all read these rows, so
they never say different things. The app writes a value of the effort's only when a person chooses Use (K2, agreed
2026-11-19).

rows(config_dir, ws, reg_rows, M) -> [row]: "key", "setting", "requires", "applies", "where", "except", "uses", "status"
    (MET, NOT_MET, READ or CONFIRMED), "ours" (what breaks it), "want" (what Use would set, "" when nothing), "sid" (its piece in the matrix),
    "from" (the customer's heading or place), "sentence", "doc"
settle(config_dir, ws, keys, use) -> [what was set]: the rules are confirmed, and with use the effort takes their values
Rules only (No AI); nothing leaves the PC. Standard library only."""
import effortformat as EFM
import formatread as FT
import subreq as SR

MET, NOT_MET, READ, CONFIRMED = "Met", "Not met", SR.NOT_CONFIRMED, "Confirmed"
ORDER = {NOT_MET: 0, READ: 1, MET: 2, CONFIRMED: 3}
SETTING = {"Font": "Body text", FT.TABLES: "Text in tables and figures", FT.HEADERS: "Text in headers and footers", "Proposal": "Page limit"}
GROUP = "Formatting"                      # the matrix's group for them: never a section to write


def _num(v):
    try:
        return f"{float(v):g}"
    except (TypeError, ValueError):
        return str(v)


def _said(key, v):
    """A value of the effort's, in words: '11 pt', '1 in margins', 'Double spacing'."""
    if v in (None, ""):
        return "not set"
    kind = EFM.FIELD[key][4]
    if kind == "size":
        return f"{_num(v)} pt"
    if kind == "inches":
        return f"{_num(v)} in"
    if kind == "spacing":
        return {"single": "single spacing", "double": "double spacing"}.get(v, f"{v} line spacing")
    return str(v)


def _words(vals):
    """{look key: value} in one line; the four margins read as one when they are the same."""
    out = []
    sides = [k for k in vals if k.startswith("margin_")]
    size = next((k for k in ("body_size", "table_size") if k in vals), "")
    font = next((k for k in ("body_font", "table_font") if k in vals), "")
    if size or font:
        out.append(" ".join(_said(k, vals[k]) for k in (size, font) if k))
    if "caption_size" in vals:
        out.append(f"captions {_said('caption_size', vals['caption_size'])}")
    if sides:
        same = len({_num(vals[k]) for k in sides}) == 1
        out.append(f"{_num(vals[sides[0]])} in margins" if same else
                   "margins " + ", ".join(f"{k[7:]} {_num(vals[k])}" for k in sides) + " in")
    if "space_after_body" in vals:
        out.append(f"{_num(vals['space_after_body'])} pt between paragraphs")
    out += [_said(k, vals[k]) for k in ("line_spacing", "paper") if k in vals]
    return ", ".join(out)


def _volume_id(config_dir, ws, where, M):
    """The effort's volume profile a rule for one volume is for ('Volume II' of our outline, 'Volume II Management' ->
    the Management profile), or None when the app cannot tell."""
    data, _eid, _d, vols = EFM.ids(config_dir, ws)
    title = ""
    for o in (getattr(M, "outline", None) or []) if M is not None else []:
        lab = f"{o.get('num', '')} {o.get('title', '')}".strip()
        if lab.casefold().startswith(where.casefold() + " ") or lab.casefold() == where.casefold():
            title = lab.casefold()
            break
    import prodrules as PRL
    for pid in vols if title else ():
        first = PRL.type_of(data, pid)["name"].split()[0].casefold()
        if len(first) > 3 and first in title:
            return pid
    return None


def _fields(config_dir, ws, r, M):
    """({look key: (wanted value, the customer's words)}, {look key: the effort's value}, volume profile or None)."""
    vol = FT.volume_in(r.get("subject", "")) if r.get("kind") == "Format" else ""
    want = EFM.rfp([dict(r, subject=FT.base(r["subject"]))]) if r.get("kind") == "Format" else {}
    tid = _volume_id(config_dir, ws, vol, M) if vol else None
    now = {k: EFM.get(config_dir, ws, k, tid)["shown"] for k in want}
    return want, now, tid


def _breaks(want, now, r):
    out = [k for k in want if EFM.breaks(now[k], k, want)]
    if str(r.get("value", "")).lower().startswith("no larger than"):      # a largest size: met when ours is no larger
        n = __import__("re").search(r"[\d.]+", r["value"])
        key = "table_size" if FT.base(r["subject"]) == FT.TABLES else "body_size"
        if n and key in now and float(now[key]) > float(n.group(0)):
            out.append(key)
    return out


def _banned(config_dir, ws, r):
    """The fonts the customer does not allow that the effort uses."""
    bad = {x.casefold() for x in FT.faces(r.get("value", ""))}
    used = {str(EFM.get(config_dir, ws, k)["shown"] or "") for k in ("body_font", "table_font", "caption_font", "heading_font")}
    return sorted(x for x in used if x.casefold() in bad), sorted(x for x in used if x)


def row_of(config_dir, ws, r, M=None):
    p = FT.parts(r)
    kind, subj = r.get("kind"), FT.base(r.get("subject", ""))
    want, now, tid = _fields(config_dir, ws, r, M)
    vol = FT.volume_in(r.get("subject", "")) if kind == "Format" else ""
    broken = _breaks(want, now, r)
    status, uses = (NOT_MET if broken else MET) if want else CONFIRMED, _words(now)
    if subj == FT.BANNED and FT.faces(r.get("value", "")):
        hit, used = _banned(config_dir, ws, r)
        status, uses = NOT_MET if hit else MET, ", ".join(used)
    if SR.unconfirmed(r):
        met = status
        status = READ
    else:
        met = status
    if kind == "Page limit":
        setting = "Page limit" if subj in ("", "Proposal") else f"Page limit, {subj}"
    else:
        setting = SETTING.get(subj, subj)
    can = [k for k in broken if k in want] if not vol or tid else []
    return {"key": r["key"], "kind": kind, "subject": r.get("subject", ""), "setting": setting, "requires": FT.say(p),
            "applies": p["applies"], "where": p["where"], "except": p["except"], "uses": uses, "status": status, "met": met != NOT_MET,
            "ours": _words({k: now[k] for k in broken}) or ("" if met != NOT_MET else uses),        # what breaks the rule
            "want": _words({k: want[k][0] for k in can}), "fields": {k: want[k][0] for k in can}, "tid": tid,
            "sid": r.get("sid", ""), "from": _from(r), "sentence": r.get("sentence", ""), "doc": r.get("doc", ""), "manual": bool(r.get("manual"))}


def _from(r):
    import formatreq as FR
    return FR._where(r)


def _norm(s):
    return " ".join((s or "").split()).casefold()


def _pieces(M):
    return [(_norm(it.get("text")), it) for it in M.items if it.get("type") != "Heading"] if M is not None else []


def rows(config_dir, ws, reg_rows, M=None):
    """Every rule of the customer's, what is not met first. A rule marked on its piece and read by the app too is once."""
    out, seen, texts = [], {}, None
    src = [r for r in reg_rows or () if r.get("kind") in ("Page limit", "Format") and not r.get("removed")]
    for r in sorted(src, key=lambda r: not r.get("manual")):              # what a person said first
        k = (r["key"], _norm(r.get("sentence")) if r["key"] in seen else "")
        if r["key"] in seen and (_norm(r.get("sentence")) == seen[r["key"]] or not SR.unconfirmed(r)):
            continue
        seen.setdefault(r["key"], _norm(r.get("sentence")))
        if k in seen:
            continue
        x = row_of(config_dir, ws, r, M)
        if not x["sid"] and M is not None:
            texts = _pieces(M) if texts is None else texts
            want = _norm(x["sentence"])
            it = next((it for t, it in texts if t and want and (t == want or (len(t) > 20 and (t in want or want in t)))), None)
            x["sid"] = it["id"] if it else ""
        if x["sid"] and M is not None:
            import goesto as GT
            it = next((i for i in M.items if i.get("id") == x["sid"]), None)
            if it is not None:
                h = GT.name(*GT.heading(M, it))
                x["from"] = ", ".join(b for b in (h, f"page {it['page']}" if it.get("page") else "") if b) or x["from"]
        out.append(x)
    return sorted(out, key=lambda x: (ORDER[x["status"]], x["kind"] != "Page limit", x["setting"]))


def for_ws(config_dir, ws, M=None):
    """rows() from the effort's own files ([] with no effort)."""
    if ws is None:
        return []
    import docversions as DV
    lib = DV.Library(ws.p("documents")).load()
    return rows(config_dir, ws, SR.Register(lib).rows(), M)


def asked(config_dir, ws, M=None):
    """{(look key, volume profile, "" for every volume, or "*" for one the app cannot place): the value the customer
    asks for}: what a value of the effort's was set for (4.334.0, TS-3)."""
    if ws is None:
        return {}
    import docversions as DV
    out = {}
    for r in SR.Register(DV.Library(ws.p("documents")).load()).rows():
        if r.get("kind") != "Format" or r.get("removed"):
            continue
        want, _now, tid = _fields(config_dir, ws, r, M)
        vol = FT.volume_in(r.get("subject", ""))
        for k, v in want.items():
            out[(k, (tid or "*") if vol else "")] = v[0]
    return out


def counts(rs):
    """{"all", "not", "read"} for the line above the table."""
    return {"all": len(rs), "not": sum(1 for x in rs if x["status"] == NOT_MET), "read": sum(1 for x in rs if x["status"] == READ)}


def settle(config_dir, ws, xs, use=False):
    """The rules given (rows of rows()) count as the customer's from now on; with use, the effort takes the values it
    does not meet. Returns [(field, value)] set."""
    import rulelimits as RL
    RL.confirm(ws, [x["key"] for x in xs if x["status"] == READ])
    done = []
    for x in xs if use else ():
        for k, v in x["fields"].items():
            EFM.set_value(config_dir, ws, k, v, x["tid"])
            done.append((k, v))
    RL.refresh_effort(ws)
    return done


def unmark(ws, sid):
    """Take the Mark Off: the rules a person filed from this piece go. What the app read itself is Read, Not Confirmed
    again. Returns how many went."""
    import docversions as DV
    import rulelimits as RL
    reg = SR.Register(DV.Library(ws.p("documents")).load())
    keys = [m["key"] for m in reg.state["manual"] if (m.get("source") or {}).get("sid") == sid and sid]
    for k in keys:
        reg.remove_manual(k)
    for k in keys:
        st = reg.state["items"].get(k)
        if st and st.pop("confirmed", None):
            reg.save()
    if keys:
        RL.refresh_effort(ws)
    return len(keys)


SUBJECTS = ("Font", FT.TABLES, FT.HEADERS, "Margins", "Page size", "Line spacing", FT.LINES_TABLES, FT.BETWEEN, FT.FOLDOUTS,
            FT.RUNNING, FT.BANNED, "Page limit", FT.NOT_COUNTED)


def typed(what, value, where=""):
    """(kind, subject, value) for a rule a person writes in the menu: what, its value, and the volume or section it is for."""
    value, where = " ".join((value or "").split()), " ".join((where or "").split())
    whole = where.casefold() in ("", "whole proposal", "proposal")
    if what == "Page limit":
        n = value if not value.isdigit() else f"{value} page{'s' if value != '1' else ''}"
        return "Page limit", "Proposal" if whole else where, n
    v = SR.volume_key(where) if not whole else ""
    return "Format", f"{what} ({v})" if v else what if whole else f"{what} ({where})", value


# ------------------------------------------------------------------ the matrix's Formatting group
GROUP_NOTE = "The customer's formatting rules. None of these is a section to write."


def rule_words(x):
    """One rule in a line: 'Body text: at least 12-point (Volume II)'."""
    where = "" if x["where"] in ("", "Whole proposal") or x["where"] in x["setting"] else f" ({x['where']})"
    return f"{x['setting']}: {x['requires']}{where}" + (f", except {x['except']}" if x["except"] else "")


def sheet(wb, xs, name=GROUP):
    """The Formatting sheet of an exported matrix: each rule with its source and whether the effort meets it."""
    from compliance import clean_chars
    from openpyxl.styles import Alignment, Font, PatternFill
    ws = wb.create_sheet(name)
    ws.append([GROUP_NOTE]); ws["A1"].font = Font(italic=True, color="475569")
    ws.append(["From", "Rule", "The effort uses", "Status", "The customer's words", "Source document"])
    for c in ws[2]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="0F766E")
    for x in xs:
        ws.append([clean_chars(v) for v in (x["from"], rule_words(x), x["uses"], x["status"], x["sentence"], x["doc"])])
        for c in ws[ws.max_row]:
            c.alignment = Alignment(vertical="top", wrap_text=True)
            if isinstance(c.value, str) and c.value[:1] in "=+-@":
                c.data_type = "s"
    for col, w in zip("ABCDEF", (30, 44, 28, 22, 70, 28)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A3"
    return ws
