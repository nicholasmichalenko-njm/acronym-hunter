"""The Slides switch of a writing rule (4.367.0, LD-2; open item 300; claude/stationkeeper-technical-editing-direction.md,
"Large PowerPoint decks"; Nicholas's card of 2026-12-28 08:23 MT, "Same rules, with a Slides switch"). One Rules page: a rule
turned off for slides still holds in documents, and a rule that is off is off for slides too.

What is kept is only what departs from the start: "slides" {rule: true | false} in rules.json for every effort, and in the
effort's rules for one effort, where a fixed rule may change too (it still holds in documents, so it is no customer exception).
The column and the macros' key are agreed on claude/stationkeeper-column-lists-for-both-tools.md, "Large decks: the added keys".

no_meaning(rule)                      -> it never runs on a deck: a cross-reference, a field code, what is left in the file
standard(config_dir, rule), of(config_dir, rule, ws) -> True, False, or None with no meaning on a slide
mark(config_dir, ws, r)               r's "slides", "std_slides" and "slides_set", for ruleset's list
set_slides(config_dir, rule, on, ws)  for every effort (ws None) or this one; None when the rule has no Slides
off(config_dir, ws)                   -> the rules Copy Review leaves out of a deck
Rules only (No AI); nothing leaves the PC."""
START_OFF = ("numbers_small", "num_start", "long_sentence", "list_lead", "short_last", "blank_paras", "captions")
NONE = ("keep_together", "file_left")
KEY = "slides"
COLUMN = "Slides"


def no_meaning(rid):
    import techedit as T
    r = T.RULE.get(rid)
    return r is None or rid in NONE or r["group"] in ("Cross-references", "Field codes")


def _kept(config_dir, ws=None):
    if ws is None:
        import rulebook as RB
        return dict(RB.load(config_dir).get(KEY) or {})
    import ruleset as RS
    return dict((ws.get(RS.EFFORT_KEY) or {}).get(KEY) or {})


def _of(rid, every, own):
    return None if no_meaning(rid) else bool(own.get(rid, every.get(rid, rid not in START_OFF)))


def standard(config_dir, rid):
    return _of(rid, _kept(config_dir), {})


def of(config_dir, rid, ws=None):
    return _of(rid, _kept(config_dir), _kept(config_dir, ws) if ws is not None else {})


def mark(config_dir, ws, rows):
    every, own = _kept(config_dir), _kept(config_dir, ws) if ws is not None else {}
    for r in rows:
        r["std_slides"], r["slides"] = _of(r["id"], every, {}), _of(r["id"], every, own)
        r["slides_set"] = r["slides"] != r["std_slides"]
        r["set"] = r["set"] or r["slides_set"]
    return rows


def set_slides(config_dir, rid, on, ws=None):
    if no_meaning(rid):
        return None
    on, d = bool(on), _kept(config_dir, ws)
    start = rid not in START_OFF if ws is None else standard(config_dir, rid)
    if on == start:
        d.pop(rid, None)
    else:
        d[rid] = on
    if ws is None:
        import rulebook as RB
        RB.save(config_dir, dict(RB.load(config_dir), **{KEY: d}))
        return on
    import ruleset as RS
    body = {k: v for k, v in dict(ws.get(RS.EFFORT_KEY) or {}).items() if k != KEY}
    ws.set(RS.EFFORT_KEY, dict(body, **({KEY: d} if d else {})))
    RS.save_effort(ws, RS.effort(ws))                          # the effort's workbook follows
    return on


def off(config_dir, ws=None):
    import ruleset as RS
    import techedit as T
    every, own = _kept(config_dir), _kept(config_dir, ws) if ws is not None else {}
    return sorted(set(RS.writing_off(config_dir, ws)) | {rid for rid in T.RULE if not _of(rid, every, own)})
