"""The customer's limits and the page-limited preset (RU3 of claude/stationkeeper-rules-direction.md, his cards RQ3 and
RQ4 of 2026-12-18; RC5 of the same page, his card of 2026-12-20 20:08 MT, "Today's three, plus four"). Kept apart from
ruleset for size; ruleset names everything here as its own. Rules only; nothing leaves the PC."""
import diag

# ------------------------------------------------------------------ RU3: customer limits and presets
# his card RQ4 (2026-12-18 20:32 MT, "A few tight values, editable"): marking an effort page-limited applies these.
# RC5 (his card of 2026-12-20 20:08 MT, "Today's three, plus four"): space before headings, captions, text in graphics at
# the customer's smallest for tables and figures, and (a rule, not a value) the short last line flag in Copy Review.
CUSTOMER_MIN = "the customer's smallest"
PAGE_LIMITED = {"line_spacing": "single", "space_after_body": 6, "table_size": CUSTOMER_MIN,
                "heading_before": 6, "caption_size": 9, "graphics_text": CUSTOMER_MIN}
PRESET_TEXT = {"line_spacing": "When page-limited, body text line spacing is {v}.",
               "space_after_body": "When page-limited, body text has {v} pt after each paragraph.",
               "table_size": "When page-limited, table text is {v} pt.",
               "heading_before": "When page-limited, headings 1 to 3 have {v} pt before them.",
               "caption_size": "When page-limited, captions are {v} pt.",
               "graphics_text": "When page-limited, text in graphics is {v} pt."}
PRESET_OPTIONS = {"space_after_body": (0, 3, 6), "table_size": (CUSTOMER_MIN, 8, 9, 10), "heading_before": (0, 3, 6, 12),
                  "caption_size": (CUSTOMER_MIN, 8, 9, 10), "graphics_text": (CUSTOMER_MIN, 6, 7, 8)}
GRAPHICS_KEY = "graphics_text"            # a graphics value (std["graphics"]["min_text_pt"]), not a look field
LIMIT_OF = {"graphics_text": "table_size"}             # caption_size has its own limit (EFM.rfp)   # the customer's smallest for tables and figures


def plain(key):
    """True for a value of the preset that is a value of the Page-Limited set (4.332.0); the others follow what each
    customer asks, so they stay on Rules."""
    return PAGE_LIMITED.get(key) != CUSTOMER_MIN


def _limited_set(config_dir):
    """The Page-Limited set's id while there is one: the plain values are kept there."""
    import globalsets as GSS
    return GSS.LIMITED if GSS.get(config_dir, GSS.LIMITED) else ""


def preset(config_dir):
    """The page-limited preset: the plain values as the Page-Limited set has them, the rest as Rules keeps them."""
    import rulebook as RB
    got = dict(PAGE_LIMITED)
    got.update({k: v for k, v in ((RB.load_extra(config_dir).get("presets") or {}).get("page_limited") or {}).items() if k in got})
    sid = _limited_set(config_dir)
    if sid:
        import effortset as ES
        import prodrules as PRL
        with ES.as_set(sid):
            v = PRL.load(config_dir)["company"].get("variables") or {}
        got.update({k: v[k] for k in got if plain(k) and v.get(k) not in (None, "")})
    return got


def _typed(key, s):
    if key == GRAPHICS_KEY:
        try:
            x = float(s.replace("pt", "").strip())
        except ValueError:
            return None
        return int(x) if x == int(x) else x
    import ruleset as RS
    return RS.typed_look(key, s)


def set_preset(config_dir, key, v):
    import rulebook as RB
    if key not in PAGE_LIMITED:
        return None
    pr = dict(RB.load_extra(config_dir).get("presets") or {})
    pl = dict(pr.get("page_limited") or {})
    s = " ".join(str(v if v is not None else "").split())
    if s.casefold() in ("", CUSTOMER_MIN.casefold()) and PAGE_LIMITED[key] == CUSTOMER_MIN:
        val = CUSTOMER_MIN
    else:
        val = _typed(key, s)
        if val is None:
            return None
    sid = _limited_set(config_dir) if plain(key) else ""
    if sid:                                                # 4.332.0: a value of the Page-Limited set, one home
        import effortset as ES
        import prodrules as PRL
        with ES.as_set(sid):
            data = PRL.load(config_dir)
            data["company"].setdefault("variables", {})[key] = val
            PRL.save(config_dir, data)
        return val
    if val == PAGE_LIMITED[key]:
        pl.pop(key, None)
    else:
        pl[key] = val
    pr["page_limited"] = pl
    RB.save_extra(config_dir, presets={k: x for k, x in pr.items() if x})
    return preset(config_dir)[key]


def _starts(ws):
    import effortset as ES
    return ES.info(ws.root).get("starts") or {} if getattr(ws, "root", "") else {}


def preset_layer(config_dir, ws):
    """The layer the page-limited preset adds for an effort marked page-limited (kept by sync_effort): the effort's own
    values still win over it. Empty for any other effort."""
    from ruleset import EFFORT_KEY
    d = (ws.get(EFFORT_KEY) if ws is not None else None) or {}
    if not d.get("page_limited"):
        return {}
    starts = _starts(ws)
    if starts and not starts.get("kept") and starts.get("id") != "limited":
        return {}                                          # 4.332.0: an effort started from a set has that set's values
    v, g = {}, {}
    for key, val in preset(config_dir).items():
        if starts and not starts.get("kept") and plain(key):
            continue                                       # written into the set it started from
        if val == CUSTOMER_MIN:
            lim = (d.get("limits") or {}).get(LIMIT_OF.get(key, key))
            if not lim:
                continue
            val = lim[0]
        if key == GRAPHICS_KEY:
            g["min_text_pt"] = val
        else:
            v[key] = val
    out = {}
    if v:
        out["variables"] = v
    if g:
        out["graphics"] = g
    return out


def customer_limits(rows):
    """{look key: (value, what the customer says, where)} from Shred's submission requirements (Format rows)."""
    import effortformat as EFM
    import formatreq as FR
    out = {}
    where = {}
    for r in rows or []:
        if r.get("kind") == "Format":
            where.setdefault(r.get("subject", ""), FR._where(r))
    for key, (val, said) in EFM.rfp(rows or []).items():
        out[key] = (val, said, where.get(said.split(":", 1)[0], ""))
    return out


def sync_effort(ws, rows, page_limited):
    """What the customer requires and whether the effort is page-limited, kept on the effort so every reader (the
    standard in force, the template, the macros) sees the same. Returns True when it changed."""
    if ws is None:
        return False
    from ruleset import EFFORT_KEY
    d = dict(ws.get(EFFORT_KEY) or {})
    import subreq as SR
    lim = {k: list(v) for k, v in customer_limits(SR.holding(rows)).items()}
    # 4.303.0 (SF-1; his card of 2026-12-22 19:37 MT, "Show it, but hold nothing"): what was read and not confirmed, apart
    read = {k: list(v) for k, v in customer_limits([r for r in rows or () if SR.unconfirmed(r)]).items() if k not in lim}
    pl = page_limited is True
    if (d.get("limits") or {}) == lim and (d.get("limits_read") or {}) == read and bool(d.get("page_limited")) == pl:
        return False
    d["limits"], d["limits_read"] = lim, read
    if pl:
        d["page_limited"] = True
    else:
        d.pop("page_limited", None)
    ws.set(EFFORT_KEY, {k: v for k, v in d.items() if v})
    try:
        __import__("teamlib").mark_effort_dirty(ws)
    except Exception:  # noqa: BLE001
        diag.swallowed()
    return True


def refresh_effort(ws):
    """sync_effort from the effort's own files (Shred's submission requirements and the page-limited mark), for the
    places that change them or read them: opening the effort, Effort Home's save, Rules, Make template, the macros."""
    if ws is None:
        return False
    try:
        import docversions as DV
        import effortrec as R
        import formatreq as FR
        import subreq as SR
        lib = DV.Library(ws.p("documents")).load()
        rows = SR.Register(lib).rows()
        return sync_effort(ws, rows, FR.for_effort(lib, R.Record(ws.root))["page_limited"])
    except Exception:  # noqa: BLE001
        diag.swallowed()
        return False


def limit_of(ws, key):
    from ruleset import EFFORT_KEY
    d = (ws.get(EFFORT_KEY) if ws is not None else None) or {}
    lim = (d.get("limits") or {}).get(key)
    return tuple(lim) if lim else None


def limit_read(ws, key):
    """What the app read for this value and nobody confirmed: (value, what the customer says, where), or None."""
    from ruleset import EFFORT_KEY
    lim = (((ws.get(EFFORT_KEY) if ws is not None else None) or {}).get("limits_read") or {}).get(key)
    return tuple(lim) if lim else None


def confirm(ws, keys):
    """A person says what the app read is right: it counts as the customer's rule from now on. Returns how many."""
    import docversions as DV
    import subreq as SR
    if ws is None or not keys:
        return 0
    reg = SR.Register(DV.Library(ws.p("documents")).load())
    have = {r["key"] for r in reg.rows() if SR.unconfirmed(r)}
    n = sum(1 for k in dict.fromkeys(keys) if k in have and reg.confirm(k))
    if n:
        refresh_effort(ws)
    return n


def fit_to(r):
    """The nearest value that meets the customer's limit (his card RQ3: red, one click to fit), or None."""
    return r.get("fit")


def fit(config_dir, rid, ws):
    """Fit to: this effort's value set to the nearest that meets the limit; nothing else changes."""
    import ruleset as RS
    r = RS.get(config_dir, rid, ws)
    if r is None or not r.get("breaks") or r.get("fit") is None:
        return None
    return RS.set_look(config_dir, r["field"], r["fit"], ws)
