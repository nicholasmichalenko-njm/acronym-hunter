"""Rules as the central place for standards and guardrails (RC-A to RC-C of claude/stationkeeper-rules-direction.md,
open item 215, his cards RC1 to RC5 of 2026-12-20 18:36 to 20:08 MT). On top of ruleset's one list:

- Applies (RC2, "Applies tag, tighter value under"): when a rule applies, Always (no tag), Page-limited, By effort type or
  When CUI. A rule that does not apply to the effort open is Not in force. A value the page-limited preset tightens is
  written under the rule it tightens (the preset's own rows fold into the rules they change).
- Graphics and Submission (RC3, "Yes, as Graphics and Submission"): the graphics rules G1 to G10 (prodgraphics, kept in
  the standards' "graphics" values, never a second copy) and the final package rules (finalcheck, pkgcheck), with the
  values Shred finds read in and changed there.
- Strength (RC4, "Must holds Submit, Should flags"; named Required and Not required at his word of 2026-12-20 20:36 MT):
  every rule is Required or not. A Required finding holds Submit until it is
  fixed or the rule is set for the effort; any other finding is flagged and Submit goes ahead. Ticked on the Global
  Standards only, and only on a PC that keeps them (can_keep: it can write to the linked Global Standards folder, or no
  folder is linked); kept in rules.json "guard", never in the workbook.
- Two new rules (Claude's call 2, his to change): the CUI banner and block on every page when the effort is CUI, and no
  author names, company paths or template names in a file's properties.

Rules only; nothing leaves the PC."""
import diag
import ruleset as RS

GRAPHICS, SUBMISSION = "Graphics", "Submission"
SECTIONS = (RS.TECH, RS.STYLE, RS.FORMATTING, GRAPHICS, SUBMISSION)   # his card 2026-12-20 20:35 MT, "Split Writing in two"
OLD_SECTION = {RS.WRITING: RS.TECH, RS.LOOK: RS.FORMATTING}       # the names before, for a caller that still says them
READ = "read"                                  # a value read from where it is set (Shred, Formatting, Checks)
KIND_WORD = dict(RS.KIND_WORD, **{READ: "Read from elsewhere"})
ALWAYS, PL, TYPE, CUI = "Always", "Page-limited", "By effort type", "When CUI"
APPLIES = (ALWAYS, PL, TYPE, CUI)
MUST, SHOULD = "Required", "Not required"            # his words 2026-12-20 20:36 MT: "Must column should be Required"
STRENGTHS = (MUST, SHOULD)
NOT_IN_FORCE = "Not in force"
STRENGTH_TEXT = {MUST: "Required. A finding holds Submit until it is fixed or the rule is set for the effort.",
                 SHOULD: "Not required. A finding is flagged; Submit goes ahead."}

# Claude's call 3 (his to change on the Global Standards): the rules that start as Must. Fixed Chicago rules are Must too.
MUST_START = {"placeholders", "file_left", "R3", "R9", "L-body_font", "L-body_size", "L-marking", "C-cui_banner",
              "G-caption", "S-pages", "S-file_size", "S-text", "S-all", "S-meta",
              "S-pdf_word", "S-pdf_comments"}
PL_ONLY = {"short_last", "S-pages", "S-left_out"}            # rules in force only when the effort is page-limited
CUI_ONLY = {"C-cui_banner"}
TYPE_RULES = {"R4"}                                          # Rule 4: style names follow the response type
# the preset's keys, by the rule each tightens (RC2: the tighter value is written under its rule)
PRESET_RULE = {"line_spacing": "L-line_spacing", "space_after_body": "L-space_after_body", "table_size": "L-table_size",
               "heading_before": "L-heading_before", "caption_size": "L-caption_size", "graphics_text": "G-min_text_pt"}
RULE_PRESET = {v: k for k, v in PRESET_RULE.items()}


# ------------------------------------------------------------------ stored: strength, the new switches
def _guard(config_dir):
    import rulebook as RB
    return dict(RB.load(config_dir).get("guard") or {})


def _save_guard(config_dir, g):
    import rulebook as RB
    d = RB.load(config_dir)
    d["guard"] = {k: v for k, v in g.items() if v}
    RB.save(config_dir, d)


def can_keep(settings=None):
    """True when this PC may tick Required: it can write to the linked Global Standards folder (the folder's own lock,
    as for every Global update), or it is linked to none (its standards are its own)."""
    import globalfolder as GF
    folder = GF.folder(settings)
    return not folder or GF.can_update(folder)


def default_strength(r):
    if r["id"] in MUST_START:
        return MUST
    if r.get("tab") == RS.WRITING and r.get("kind") == RS.FIXED and r.get("chicago"):
        return MUST
    return SHOULD


def set_strength(config_dir, rid, strength, default=None):
    """A rule's strength for every effort (Global Standards only). Back to its starting strength keeps nothing."""
    if strength not in STRENGTHS:
        return None
    g = _guard(config_dir)
    s = dict(g.get("strength") or {})
    default = default if default is not None else _start(config_dir, rid)
    if strength == default:
        s.pop(rid, None)
    else:
        s[rid] = strength
    g["strength"] = s
    _save_guard(config_dir, g)
    return strength


# ------------------------------------------------------------------ the effort: page-limited, CUI
def page_limited(ws):
    return bool(((ws.get(RS.EFFORT_KEY) if ws is not None else None) or {}).get("page_limited"))


def is_cui(ws):
    """True when the effort is CUI: its declared sensitivity (Edit details) or its documents read as CUI, and no higher."""
    if ws is None:
        return False
    import sensitivity as S
    try:
        import branding as BR
        import effortrec as R
        declared = S.level_of_words(BR.identity(R.Record(ws.root)).get("sensitivity", ""))
    except Exception:  # noqa: BLE001
        diag.swallowed()
        declared = -1
    docs = -1
    try:
        import docversions as DV
        lib = DV.Library(ws.p("documents")).load()
        docs = max([d.get("sensitivity", -1) for d in lib.all if isinstance(d.get("sensitivity", -1), int)] + [-1])
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return max(declared, docs) == S.CUI


def shred_rows(ws):
    """Shred's submission requirements for the effort ([] without one)."""
    if ws is None:
        return []
    try:
        import docversions as DV
        import subreq as SR
        return SR.Register(DV.Library(ws.p("documents")).load()).rows()
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return []


def _type_keys(config_dir):
    """The look values some effort type sets apart from the Global Standards (tagged By effort type)."""
    import effortformat as EFM
    import prodrules as PRL
    out = set()
    try:
        data = PRL.load(config_dir)
        base = data["company"]
        for e in data.get("effort_types") or []:
            std = PRL.resolved_type(data, data["default"], e["id"])
            out.update(k for k in EFM.FIELD if EFM.value(std, k) != EFM.value(base, k))
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return out


# ------------------------------------------------------------------ Graphics (G1 to G10, prodgraphics)
# key, group, sentence ({v} the value), kind, choices, G codes
G_ROWS = (
    ("types", "Pictures", "Pictures are one of these types: {v}.", RS.CHOICE,
     ("PNG, JPEG, EMF, WMF, SVG", "PNG, JPEG, EMF, SVG", "PNG, JPEG"), "G1"),
    ("min_ppi", "Pictures", "Pictures are at least {v} ppi at the size they are placed.", RS.CHOICE, (96, 150, 200, 300), "G2"),
    ("max_width", "Pictures", "Pictures fit {v}.", RS.CHOICE, ("within the margins", "any width"), "G3"),
    ("rgb_only", "Pictures", "No picture is CMYK.", RS.SWITCH, (), "G8"),
    ("max_file_mb", "Pictures", "No picture file inside a document is over {v} MB.", RS.CHOICE, (5, 10, 20, 25), "G9"),
    ("fonts", "Text in graphics", "Text in drawings, charts and text boxes is set in {v}.", READ, (), "G4"),
    ("min_text_pt", "Text in graphics", "Text in drawings, charts and text boxes is at least {v} pt.", RS.CHOICE,
     (6, 7, 8, 9, 10), "G5"),
    ("ocr_text", "Text in graphics", "The size of text inside pictures is estimated with the OCR reader.", RS.SWITCH, (), "G10"),
    ("caption", "Captions and alt text", "Every figure has a caption next to it.", RS.SWITCH, (), "G6"),
    ("alt_text", "Captions and alt text", "Every picture has alt text.", RS.SWITCH, (), "G7"),
)
G_KEPT = "Checked by Audit, Fix a Copy and Submission Check ({c}); kept in the standards' graphics values"


def _g_show(key, v):
    if key == "types":
        import prodgraphics as PG
        return ", ".join(PG.TYPE_NAMES.get(t, t.upper()) for t in (v or [])) or "any type"
    if key == "max_width":
        return "within the margins" if v == "margins" else "any width" if not v else "set width"
    if key == "fonts":
        return ", ".join(v or []) or "the body, table and caption fonts"
    return RS._show(v)


def g_typed(key, v):
    """A graphics value as typed, in the form the standards keep; None when it cannot be read."""
    s = " ".join(str(v if v is not None else "").split())
    if key == "types":
        got = [x.strip().lower().replace("jpg", "jpeg") for x in s.split(",") if x.strip()]
        return got or None
    if key == "max_width":
        return "margins" if s.casefold().startswith("within") else "" if s.casefold().startswith("any") else None
    try:
        x = float(s.replace("pt", "").replace("ppi", "").replace("MB", "").strip())
    except ValueError:
        return None
    return int(x) if x == int(x) else x


def _g_std(config_dir, ws):
    import prodgraphics as PG
    import prodrules as PRL
    if ws is None:
        return PG.rules_of(PRL.load(config_dir)["company"]), {}, {}
    import effortformat as EFM
    pre = (RS.preset_layer(config_dir, ws).get("graphics") or {})
    return PG.rules_of(EFM.team_std(config_dir, ws)), dict(EFM.layer(ws).get("graphics") or {}), pre


def graphics(config_dir, ws=None):
    out = []
    try:
        team, own, pre = _g_std(config_dir, ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return out
    for key, group, text, kind, choices, code in G_ROWS:
        std = team.get(key)
        v = own[key] if key in own else std
        src = "This effort" if key in own else "Page-limited" if key in pre else "Global Standards"
        r = {"id": "G-" + key, "tab": GRAPHICS, "group": group, "kind": kind, "gkey": key, "chicago": "", "customer": "",
             "kept": G_KEPT.format(c=code), "where": "the standards' graphics values", "example": "", "source": src,
             "choices": (), "options": choices, "reach": "Audit, Fix a Copy and Submission Check", "label": code}
        if kind == RS.SWITCH:
            r.update(on=bool(v), std_on=bool(std), value=None, text=text)
        else:
            r.update(on=True, value=v, std_value=std, text=text.format(v=_g_show(key, v)), shown_value=_g_show(key, v))
            if kind == READ:
                r["read_from"] = "Formatting (the fonts allowed for text in graphics)"
        r["set"] = ws is not None and src == "This effort"
        out.append(r)
    return out


def set_graphics(config_dir, key, v, ws=None):
    """A graphics value for every effort (ws None) or for this effort (None or '' takes this effort's value off).
    Returns the value now in force, or None when it cannot be read."""
    import effortformat as EFM
    import prodrules as PRL
    kind = next((k for g, _gr, _t, k, _c, _code in G_ROWS if g == key), None)
    if kind in (None, READ):
        return None
    if kind == RS.SWITCH:
        val = bool(v) if not isinstance(v, str) else RS._yes(v)
    else:
        val = g_typed(key, v) if v not in (None, "") else None
        if val is None and (ws is None or v not in (None, "")):
            return None
    if ws is None:
        data = PRL.load(config_dir)
        data["company"].setdefault("graphics", {})[key] = val
        PRL.save(config_dir, data)
    else:
        lay = EFM.layer(ws)
        team = _g_std(config_dir, ws)[0].get(key)
        if val is None or val == team:
            (lay.get("graphics") or {}).pop(key, None)
        else:
            EFM._put(lay, ("graphics", key), val)
        EFM.set_layer(ws, lay)
        RS.save_effort(ws, RS.effort(ws))                  # the effort's workbook follows
    team, own, _p = _g_std(config_dir, ws)
    return own.get(key, team.get(key))


# ------------------------------------------------------------------ Submission (the final package, Shred's values)
S_ROWS = (
    ("S-pages", "Page budget", "Each volume stays within its page limit.", READ, "Page limits"),
    ("S-left_out", "Page budget", "Pages left out of the count (the cover, contents, acronym list, forms) are ticked "
     "for each volume.", READ, "Page limits"),
    ("S-page_size", "Files", "Every page is the paper size the customer asks for.", READ, "Format rules"),
    ("S-table_lines", "Page budget", "Lines in tables and figures are no closer than the customer allows.", READ, "Format rules"),   # 4.301.0 (PL-1)
    ("S-file_size", "Files", "Each file is under the customer's size limit.", READ, "Files"),
    ("S-file_name", "Files", "File names follow the customer's naming rule.", READ, "Files"),
    ("S-text", "Files", "Every page has searchable text and every font is embedded.", RS.FIXED, "Files"),
    ("S-meta", "Files", "No author names, company paths or template names in a file's properties.", RS.FIXED, "Leftovers"),
    ("S-pdf_word", "Files", "The final PDF has every word and page of its Word file, in order.", RS.FIXED, "PDF against Word"),   # 4.361.0 (PW-1)
    ("S-pdf_comments", "Files", "No comments are left in the final PDF.", RS.FIXED, "PDF against Word"),
    ("S-pdf_marks", "Files", "The final PDF has a bookmark for each heading, no blank pages, and the right page numbers in its contents.",
     RS.FIXED, "PDF against Word"),
    ("S-all", "Package", "Every required volume and form has a file.", RS.FIXED, "Files"),
)


# 4.303.0 (SF-1): the Shred rows each Submission rule reads, so Rules can confirm what the app only read
S_FROM = {"S-pages": lambda r: r.get("kind") == "Page limit", "S-page_size": lambda r: r.get("subject") == "Page size",
          "S-table_lines": lambda r: r.get("subject") == "Line spacing in tables and figures",
          "S-file_size": lambda r: r.get("subject") == "File size", "S-file_name": lambda r: r.get("subject") == "File naming"}


def _from_shred(rid, rows, config_dir, ws):
    """What the effort's own value is, in words, read from Shred (or Formatting for the paper). 4.303.0 (SF-1): a value
    nobody confirmed says so, and gives way to a confirmed one."""
    import subreq as SR
    sure = SR.holding(rows)
    have = {(r.get("kind"), r.get("subject")) for r in sure}
    rows = sure + [dict(r, value=f"{r.get('value')} ({SR.NOT_CONFIRMED})") for r in rows
                   if SR.unconfirmed(r) and (r.get("kind"), r.get("subject")) not in have]
    if rid == "S-pages":
        got = [f"{r.get('subject')}: {r.get('value')}" for r in rows if r.get("kind") == "Page limit"]
        return "; ".join(got) or "No page limit found in Shred"
    if rid == "S-left_out":
        return "Ticked on Submission Check for each volume"
    if rid == "S-page_size":
        said = next((r.get("value") for r in rows if r.get("subject") == "Page size"), "")
        if said:
            return said
        try:
            import effortformat as EFM
            return f"{EFM.get(config_dir, ws, 'paper')['shown']} (Look: Paper; Shred found none)"
        except Exception:  # noqa: BLE001
            diag.swallowed()
            return "Look: Paper"
    if rid == "S-table_lines":
        return next((r.get("value") for r in rows if r.get("subject") == "Line spacing in tables and figures"), "") or "No rule found in Shred"
    if rid == "S-file_size":
        return next((r.get("value") for r in rows if r.get("subject") == "File size"), "") or "No limit found in Shred"
    if rid == "S-file_name":
        return next((r.get("value") for r in rows if r.get("subject") == "File naming"), "") or "No naming rule found in Shred"
    return ""


def submission(config_dir, ws=None, rows=None):
    rows = shred_rows(ws) if rows is None and ws is not None else (rows or [])
    out = []
    for rid, group, text, kind, sec in S_ROWS:
        r = {"id": rid, "tab": SUBMISSION, "group": group, "kind": kind, "text": text, "chicago": "", "customer": "",
             "kept": "Checked by Audit on each draft" if rid == "S-table_lines" else f"Checked by Submission Check ({sec})" + ("; the page limits come from Shred" if rid == "S-pages" else ""),
             "where": "Shred" if kind == READ and rid != "S-left_out" else "", "example": "", "source": "Global Standards",
             "choices": (), "options": (), "on": True, "value": None, "reach": "Submission Check, which holds Submit on a Required rule",
             "set": False}
        if kind == READ:
            r["shown_value"] = _from_shred(rid, rows, config_dir, ws) if ws is not None else "Each effort's own, read from Shred"
            r["read_from"] = "Submission Check" if rid == "S-left_out" else "Shred"
            r["confirm"] = [x["key"] for x in rows if x.get("key") and __import__("subreq").unconfirmed(x) and S_FROM.get(rid, lambda _x: False)(x)]
        out.append(r)
    return out


# ------------------------------------------------------------------ the new Look rule: the CUI banner
CUI_TEXT = "Every page carries the CUI banner, and the first page the CUI designation block."


def cui_rule(config_dir, ws=None):
    import rulebook as RB
    std_on = "C-cui_banner" not in RB.load(config_dir)["off"]
    eff_off = "C-cui_banner" in RB.effort_off(ws)
    on = std_on and not eff_off
    return {"id": "C-cui_banner", "tab": RS.LOOK, "group": "Pages and markings", "kind": RS.SWITCH, "text": CUI_TEXT,
            "on": on, "std_on": std_on, "value": None, "choices": (), "chicago": "", "customer": "", "example": "",
            "kept": "Checked by the app (Submission Check, Markings)", "where": "", "label": "",
            "source": "This effort" if (std_on and eff_off) else "Global Standards", "set": ws is not None and std_on and eff_off}


def set_switch(config_dir, rid, on, ws=None):
    """A switch on Rules that ruleset does not keep (the CUI banner, a graphics switch)."""
    if rid.startswith("G-"):
        return set_graphics(config_dir, rid[2:], bool(on), ws)
    if rid == "C-cui_banner":
        import rulebook as RB
        if ws is None:
            return RB.set_on(config_dir, rid, on)
        RB.set_effort_on(ws, rid, on)
        RS.save_effort(ws, RS.effort(ws))
        return on
    return RS.set_on(config_dir, rid, on, ws)


# ------------------------------------------------------------------ every rule, with Applies, in force and strength
def every(config_dir, ws=None, rows=None):
    """Every rule on Rules: Writing, Look (with the CUI banner), Graphics, Submission. rows: Shred's requirements, read
    once by the caller (None reads them). The page-limited preset's own rows are folded into the rules they tighten."""
    base = RS.rules(config_dir, ws)
    presets = {r["preset"]: r for r in base if r.get("preset")}
    look = [r for r in base if not r.get("preset")]
    at = max((i for i, r in enumerate(look) if r["tab"] == RS.LOOK and r["group"] == "Pages and markings"), default=len(look) - 1)
    look.insert(at + 1, cui_rule(config_dir, ws))
    out = look + graphics(config_dir, ws) + submission(config_dir, ws, rows)
    annotate(config_dir, out, ws, presets)
    return out


def annotate(config_dir, rules, ws=None, presets=None):
    """Each rule's "applies", "in_force", "strength" (and "strength_std", its starting one), and the page-limited value
    under it ("pl_value", "pl_key")."""
    g = _guard(config_dir)
    strengths = dict(g.get("strength") or {})
    tkeys = _type_keys(config_dir)
    pre = RS.preset(config_dir)
    pl, cui = page_limited(ws), is_cui(ws)
    for r in rules:
        rid = r["id"]
        r.setdefault("shown", RS.OURS)                     # Graphics, Submission and the CUI banner are ours
        if "affects" not in r:
            r["affects"] = RS.affects(r)
        if rid in PL_ONLY:
            a = PL
        elif rid in CUI_ONLY:
            a = CUI
        elif rid in TYPE_RULES or (rid.startswith("L-") and rid[2:] in tkeys):
            a = TYPE
        else:
            a = ALWAYS
        r["applies"] = a
        r["section"] = RS.section(r)
        r["in_force"] = ws is None or (a != PL or pl) and (a != CUI or cui)
        r["strength_std"] = default_strength(r)
        r["strength"] = strengths.get(rid, r["strength_std"])
        key = RULE_PRESET.get(rid)
        if key is not None:
            r["pl_key"], r["pl_value"] = key, pre.get(key)
            r["pl_options"] = (presets or {}).get(key, {}).get("options") or RS.PRESET_OPTIONS.get(key, ())
            r["pl_now"] = ws is not None and pl and r.get("source") == "Page-limited"
    return rules


def by_id(rules):
    return {r["id"]: r for r in rules}


def _start(config_dir, rid):
    r = RS.get(config_dir, rid) if not rid.startswith(("G-", "S-", "C-")) else {"id": rid}
    return default_strength(r or {"id": rid})


def strength_of(config_dir, rid):
    """A rule's strength without building the whole list (the Submission Check reads it per line)."""
    s = (_guard(config_dir).get("strength") or {}).get(rid)
    return s if s in STRENGTHS else _start(config_dir, rid)


def for_macros(config_dir, ws, rows):
    """RF1's rows for the macros, each with when it applies and its strength (the Rules in Use report names them)."""
    have = by_id(annotate(config_dir, RS.rules(config_dir, ws), ws))
    for m in rows:
        r = have.get(m.get("id"))
        if r is not None:
            m["applies"] = r["applies"] if r["in_force"] else f"{r['applies']} ({NOT_IN_FORCE.lower()})"
            m["strength"] = r["strength"]
    return rows
