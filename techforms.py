"""Copy Review's prefixes, compounds, vertical lists and units (4.263.0, TE6 of the "Later groups" in
claude/stationkeeper-technical-editing-direction.md; called by techlater.review).

    G7 prefixes     his card (2026-12-20 14:58 MT) "Closed (Chicago), with exceptions": non, re, multi, pre, co and the
                    like closed up (noncompliant, reuse, multimission, preaward, Chicago 7.96); a hyphen kept before a
                    capital or a numeral (non-US), between two a's or two i's (anti-inflammatory), where closing up makes
                    another word (re-cover, re-sign: a Check), and where the Style Sheet writes it hyphenated.
    G7 compounds    Claude's calls (stated 14:56 MT): "-ly" adverbs never hyphenated (highly reliable, 7.93); a compound
                    modifier from the starter list (or the Style Sheet) hyphenated before its noun and open after it
                    (real-time data; data in real time, 7.89 to 7.92).
    G8 lists        his card (15:00 MT) "Chicago: period only on sentences": each item starts with a capital; items that
                    are sentences end with a period, fragments with none; a list mixing both gives every item a period
                    (6.140 to 6.142). The lead-in, a full sentence, ends with a colon; items start the same way (a Check).
    G9 units        Claude's calls (14:56 MT): SI symbols in their own case and never plural or with a period (kHz, not
                    KHZ or kHzs; kg, not kgs), a number before a symbol as a numeral (five kg to 5 kg, 9.13), one unit
                    written one way in a draft (km or kilometers). Mbps is our data-rate form; Mb/s may be allowed too.
    unit powers     UP-A (his card 2026-12-21 16:42 MT "After a unit only"): in^3, m^2, s^-1 after a unit symbol, the power
                    raised suggested (in³); x^2 left alone (unitpower.py). Guide: NIST SP 811 6.1.

review(paras, sheet, acronyms, on, add) as techlater. Rules and word lists only; nothing leaves the PC."""
import re

FIX, CHECK = "Fix", "Check"
PREFIXES = ("anti", "bi", "co", "counter", "extra", "hyper", "infra", "inter", "intra", "macro", "micro", "mini", "multi", "non",
            "over", "post", "pre", "pseudo", "re", "semi", "sub", "super", "trans", "ultra", "un", "under")
HYPHEN_MODE = ("non", "multi", "anti", "semi", "pseudo", "ultra")          # when Rules says Hyphenated: the sure ones only
OTHER_WORD = {"re-cover", "re-sign", "re-create", "re-form", "re-press", "re-collect", "re-count", "re-lease", "re-mark",
              "re-serve", "re-sort", "re-treat", "re-solve", "re-act", "re-strain", "re-dress", "re-cord", "re-store", "co-op",
              "un-ionized", "re-pair", "re-present", "re-search", "re-tire", "re-turn", "re-fuse"}
NOT_LY = {"early", "only", "family", "friendly", "daily", "weekly", "monthly", "yearly", "hourly", "quarterly", "nightly", "likely",
          "unlikely", "lonely", "lovely", "costly", "timely", "orderly", "elderly", "holy", "ugly", "supply", "apply", "reply",
          "multiply", "rally", "jolly", "silly", "bodily", "assembly", "anomaly", "fly", "ally", "rely", "comply", "imply", "deadly",
          "kindly", "lively", "scholarly", "stately", "worldly", "leisurely", "homely", "lowly", "curly", "oily", "hilly", "chilly",
          "melancholy", "manly", "fatherly", "motherly", "neighborly", "beastly", "ghastly", "heavenly", "cowardly", "sickly",
          "butterfly", "firefly", "poly", "belly", "bully", "jelly", "tally", "dolly", "folly", "gully", "sully"}
COMPOUNDS = ("real time", "long term", "short term", "near term", "high level", "low level", "end to end", "state of the art",
             "low risk", "high risk", "full scale", "large scale", "small scale", "mission critical", "open source",
             "high performance", "low cost", "high quality", "full time", "part time", "up to date", "day to day",
             "off the shelf", "fault tolerant", "cost effective", "well known", "best value", "first time", "time critical")
# a word after an open compound that is not its noun (so "in real time and" is left alone)
NOT_NOUN = {"and", "or", "but", "nor", "to", "of", "in", "on", "at", "for", "with", "by", "as", "from", "into", "than", "the", "a",
            "an", "is", "are", "was", "were", "be", "been", "it", "we", "they", "that", "which", "who", "this", "these", "so", "if",
            "when", "while", "then", "also", "only", "not", "will", "can", "may", "must", "should", "would", "could", "has", "have",
            "had", "do", "does", "did", "our", "its", "their"}
# lists
BULLET = re.compile(r"^\s*(?:[\u2022\u25e6\u25aa\u25cf\u25cb\u25a0\-\u2013*]|\(?\d{1,2}[.)]|\(?[a-z][.)])\s+")
FINITE = {"is", "are", "was", "were", "will", "can", "may", "must", "should", "would", "could", "has", "have", "had", "does", "did",
          "provides", "includes", "supports", "uses", "ensures", "allows", "enables", "requires", "reduces", "keeps", "meets",
          "gives", "makes", "runs", "tracks", "holds", "reads", "writes", "sends", "checks", "covers", "handles", "manages",
          "delivers", "performs", "maintains", "owns", "leads", "shows", "lets", "needs", "becomes", "stays", "remains", "takes",
          "works", "reports", "reviews", "builds", "tests", "trains", "plans", "sets", "brings", "cuts", "saves", "adds"}
NOT_ING = {"thing", "string", "ring", "king", "wing", "spring", "bring", "sing", "sting", "swing", "nothing", "something", "everything",
           "anything", "ceiling", "morning", "evening", "during", "sibling", "darling", "pudding", "herring"}
# units: (symbol, the words for it), each matched after a number
SYMBOL_CASE = {"khz": "kHz", "mhz": "MHz", "ghz": "GHz", "thz": "THz", "hz": "Hz", "kg": "kg", "km": "km", "kw": "kW", "kv": "kV",
               "kwh": "kWh", "mbps": "Mbps", "gbps": "Gbps", "kbps": "kbps", "db": "dB", "dbm": "dBm", "dbi": "dBi", "dbw": "dBW",
               "kpa": "kPa", "mpa": "MPa", "cm": "cm", "mm": "mm"}
PLURAL = {"kgs": "kg", "kms": "km", "cms": "cm", "mms": "mm", "lbs": "lb", "mins": "min", "secs": "s", "hrs": "h", "khzs": "kHz",
          "mhzs": "MHz", "ghzs": "GHz", "dbs": "dB"}
SYMBOLS = ("kg", "km", "cm", "mm", "kHz", "MHz", "GHz", "Hz", "dB", "kW", "kV", "W", "V", "ms", "Mbps", "Gbps", "kbps", "lb", "%")
WORDS_FOR = {"km": r"kilomet(?:er|re)s?", "kg": r"kilograms?", "cm": r"centimet(?:er|re)s?", "mm": r"millimet(?:er|re)s?",
             "kHz": r"kilohertz", "MHz": r"megahertz", "GHz": r"gigahertz", "dB": r"decibels?", "kW": r"kilowatts?",
             "ms": r"milliseconds?", "Mbps": r"megabits per second", "Gbps": r"gigabits per second"}
SPELLED = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
           "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "fifty": 50, "hundred": 100}
NUM = r"\d+(?:[.,]\d+)?"


def _words():
    import techedit as T
    return T.word_list()


def _sheet_forms(sheet):
    """Every form the Style Sheet writes (its right forms and its known words), lower case."""
    out = {str(v).casefold() for v in ((sheet or {}).get("terms") or {}).values() if v}
    out |= {str(w).casefold() for w in (sheet or {}).get("words") or []}
    return out


def _running(p):
    return not p.get("heading") and not p.get("table")


# ------------------------------------------------------------------ G7: prefixes and compounds
def prefixes(p, on, add, way, words, kept):
    if not (_running(p) and on("prefix_closed")):
        return
    t = p["text"]
    if way != "Hyphenated":
        rx = r"(?<![\w-])((?i:" + "|".join(PREFIXES) + r"))-([a-z][a-z]+)\b(?!-)"    # before a capital or a numeral: kept
        for m in re.finditer(rx, t):
            pre, rest, hit = m.group(1), m.group(2), m.group(0)
            if hit.casefold() in kept or (pre[-1].lower() in "ai" and rest[0] == pre[-1].lower()) or pre.lower() == "mid":
                continue
            closed = pre + rest
            if hit.lower() in OTHER_WORD:
                add("prefix_closed", p["i"], m.start(), m.end(), closed,
                    f"Chicago 7.96 closes prefixes up, but {closed.lower()} is another word: keep the hyphen if that is the sense.",
                    level=CHECK)
                continue
            known = closed.lower() in words or closed.lower().rstrip("s") in words
            add("prefix_closed", p["i"], m.start(), m.end(), closed,
                "Chicago 7.96: a prefix is closed up (noncompliant, reuse, multimission)." + ("" if known else
                " Not in the word list: check it reads well closed."), level=FIX if known else CHECK)
    else:
        for m in re.finditer(r"\b((?i:" + "|".join(HYPHEN_MODE) + r"))([a-z]{4,})\b", t):
            if m.group(2).lower() in words and m.group(0).casefold() not in kept:
                add("prefix_closed", p["i"], m.start(), m.end(), f"{m.group(1)}-{m.group(2)}",
                    "Rules: prefixes hyphenated (ours).", level=CHECK)


def compounds(p, on, add, kept):
    t = p["text"]
    if not _running(p):
        return
    if on("ly_hyphen"):
        for m in re.finditer(r"\b([A-Za-z]{2,}ly)-([a-z]{2,})\b", t):
            if m.group(1).lower() in NOT_LY or m.group(0).casefold() in kept:
                continue
            add("ly_hyphen", p["i"], m.start(), m.end(), f"{m.group(1)} {m.group(2)}",
                "Chicago 7.93: an adverb ending in -ly is never hyphenated to the word after it (highly reliable).")
    if not on("compound_mod"):
        return
    for c in COMPOUNDS:
        parts = c.split()
        hyph = "-".join(parts)
        if hyph in kept or c in kept:
            continue
        for m in re.finditer(r"(?<![\w-])" + "-".join(re.escape(x) for x in parts) + r"(?![\w-])", t, re.I):
            after = t[m.end():]
            if re.match(r"\s*(?:[.,;:!?)]|$)", after):                # after its noun, at the end of a clause
                add("compound_mod", p["i"], m.start(), m.end(), m.group(0).replace("-", " "),
                    "Chicago 7.89: a compound is open after the noun (data in real time).")
        for m in re.finditer(r"(?<![\w-])" + r"\s+".join(re.escape(x) for x in parts) + r"(?![\w-])\s+([a-z][a-z]+)", t, re.I):
            nxt = m.group(1).lower()
            if nxt in NOT_NOUN or nxt.endswith("ly"):
                continue
            end = m.start(1) - 1
            while end > m.start() and t[end - 1].isspace():
                end -= 1
            add("compound_mod", p["i"], m.start(), end, re.sub(r"\s+", "-", t[m.start():end]),
                f"Chicago 7.89: a compound is hyphenated before the noun it describes ({hyph} {nxt}).", level=CHECK)


# ------------------------------------------------------------------ G8: vertical lists
def _item(p):
    t = p["text"]
    m = BULLET.match(t)
    off = m.end() if m else 0
    return off, t[off:]


def is_sentence(text):
    """An item reads as a sentence: two sentences in it, or five words or more with a verb after the first word."""
    if re.search(r"[.!?]\s+[A-Z]", text.strip()):
        return True
    ws = [w.strip(",.;:()").lower() for w in text.split()]
    return len(ws) >= 5 and any(w in FINITE for w in ws[1:])


def lists(paras, on, add, way):
    if not any(on(r) for r in ("list_punct", "list_caps", "list_lead", "list_parallel")):
        return
    groups, cur = [], []
    prev = None
    for p in paras:
        is_item = not p.get("table") and not p.get("heading") and p["text"].strip() and (p.get("list") or BULLET.match(p["text"]))
        if is_item and (len(cur) < 2 or cur[-1].get("box") == p.get("box")):
            if not cur:
                cur = [prev if prev is None or prev.get("box") == p.get("box") else None]
            cur.append(p)
            continue
        if len(cur) >= 3:                                          # a lead-in and two items or more
            groups.append(cur)
        cur = [None, p] if is_item else []                         # 4.367.0 (LD-2): on a slide, another shape's list is another list
        if p["text"].strip() and not is_item:
            prev = p
    if len(cur) >= 3:
        groups.append(cur)
    for g in groups:
        lead, items = g[0], g[1:]
        bodies = [_item(p) for p in items]
        kinds = [is_sentence(b) for _o, b in bodies]
        if way == "Period on every item":
            want = [True] * len(items)
        elif way == "No end marks":
            want = [False] * len(items)
        else:
            want = [any(kinds)] * len(items)
        says = (f"A list of {len(items)} items, {sum(kinds)} of them sentences. "
                + ("Chicago 6.142: when any item is a sentence, every item ends with a period." if any(kinds) and way not in
                   ("Period on every item", "No end marks") else
                   "Chicago 6.142: items that are not sentences take no end mark." if way not in ("Period on every item", "No end marks")
                   else f"Rules: {way.lower()} (ours)."))
        for p, (off, body), w in zip(items, bodies, want):
            t = p["text"]
            core = body.rstrip()
            if not core or core.endswith(":"):                    # an item that leads into a list of its own
                continue
            end = off + len(core)
            if on("list_caps"):
                m = re.match(r"[\"“(]?([a-z])", body)
                if m and not (len(body) > m.end(1) and body[m.end(1)].isupper()):
                    a = off + m.start(1)
                    wm = re.match(r"[a-z][\w'’-]*", t[a:])
                    add("list_caps", p["i"], a, a + wm.end(), wm.group(0)[0].upper() + wm.group(0)[1:],
                        "Chicago 6.142, as Rules keeps it: each item in a vertical list starts with a capital.")
            if on("list_punct"):
                tail = re.search(r"(?:[;,]\s*(?:and|or)|[.;,])$", core)
                last = re.search(r"[\w)%\]\"”’']+(?:[;,]\s*(?:and|or)|[.;,:!?])?$", core)
                if not last:
                    continue
                word = re.sub(r"(?:[;,]\s*(?:and|or)|[.;,:!?])$", "", last.group(0))
                if w and not core.endswith((".", "!", "?")):
                    add("list_punct", p["i"], off + last.start(), end, word + ".", says)
                elif not w and tail:
                    add("list_punct", p["i"], off + last.start(), end, word, says)
        if on("list_lead") and lead is not None and not lead.get("heading") and not lead.get("table"):
            lt = lead["text"].rstrip()
            if lt.endswith(".") and len(lt.split()) >= 4:
                add("list_lead", lead["i"], len(lt) - 1, len(lt), ":",
                    "Chicago 6.140: a lead-in that is a full sentence ends with a colon before a vertical list.")
        if on("list_parallel") and len(items) >= 3:
            firsts = [re.match(r"[A-Za-z']+", b.strip()) for _o, b in bodies]
            ing = [bool(f) and f.group(0).lower().endswith("ing") and len(f.group(0)) > 5 and f.group(0).lower() not in NOT_ING
                   for f in firsts]
            if sum(ing) >= 2 and not all(ing):                     # two -ing starts at least, so one noun such as Cooling is not read as a pattern
                odd = [i for i, x in enumerate(ing) if x == (sum(ing) * 2 < len(ing))]
                for i in odd:
                    p, (off, body) = items[i], bodies[i]
                    f = firsts[i]
                    if f:
                        add("list_parallel", p["i"], off + body.find(f.group(0)), off + body.find(f.group(0)) + len(f.group(0)), "",
                            "Chicago 6.140: items in a list start the same way; most items here start "
                            + ("with an -ing word." if sum(ing) * 2 >= len(ing) else "without an -ing word.") + " Reword it to match.")


# ------------------------------------------------------------------ G9: units
def units(p, on, add, minors, rate, rate_value=""):
    if on("unit_power"):                                       # UP-A: in tables and headings too, where units are written
        import unitpower as UP
        for m in UP.CARET.finditer(p["text"]):
            fix = UP.right(m.group(0))
            add("unit_power", p["i"], m.start(), m.end(), fix, f"NIST SP 811 6.1: a unit's power is written raised ({fix}).")
    if not _running(p):
        return
    t = p["text"]
    if on("unit_symbol"):
        for m in re.finditer(r"(?<![\w.])(" + NUM + r")([ \u00a0]?)([A-Za-z]{2,4})\b(\.?)", t):
            tok, dot = m.group(3), m.group(4)
            low = tok.lower()
            right = SYMBOL_CASE.get(low)
            if right and tok.isupper() and tok not in CAPS_SYMBOLS:
                continue                                           # 2 CM, 5 MM, 3 DB: read as acronyms (millions, a database)
            if right and tok != right:
                add("unit_symbol", p["i"], m.start(3), m.end(3), right, f"Chicago 10.49: the symbol is written {right}.")
            elif low in PLURAL and tok not in ("Mins",):
                add("unit_symbol", p["i"], m.start(3), m.end(3), PLURAL[low], f"Chicago 10.49: a unit symbol is never plural ({PLURAL[low]}).")
            elif dot and (right or tok in SYMBOLS) and re.match(r"\s+[a-z]", t[m.end():]):
                add("unit_symbol", p["i"], m.start(3), m.end(4), tok, "Chicago 10.49: no period after a unit symbol.")
    if on("unit_numeral"):
        rx = r"\b(" + "|".join(SPELLED) + r")([ \u00a0])(" + "|".join(re.escape(s) for s in SYMBOLS if s != "%") + r"|%|percent)(?![\w])"
        for m in re.finditer(rx, t, re.I):
            add("unit_numeral", p["i"], m.start(1), m.end(1), str(SPELLED[m.group(1).lower()]),
                "Chicago 9.13: a number with a unit symbol or a percentage is a numeral (5 kg).")
    if on("unit_mixed"):
        for sym, (minor, major) in minors.items():
            rx = (r"(?<=\d)[ \u00a0]?" + re.escape(sym) + r"\b") if minor == sym else (r"\b" + WORDS_FOR[sym] + r"\b")
            for m in re.finditer(rx, t):
                a = m.start() + (len(m.group(0)) - len(m.group(0).lstrip(" \u00a0")) if minor == sym else 0)
                add("unit_mixed", p["i"], a, m.end(), major if major == sym else WORDS_FOR_PLAIN.get(sym, major),
                    f"Chicago 10.49: one unit is written one way through the draft; this draft writes {sym} both as a symbol "
                    f"and in words, and uses {'the symbol' if major == sym else 'words'} more.", level=CHECK)
    if on("data_rate") and rate:
        bad = rate
        for m in re.finditer(r"(?<=\d)[ \u00a0]?(" + ("[MGk]bps" if bad == "Mbps" else r"[MGk]b/s") + r")\b", t):
            fix = m.group(1)[0] + ("b/s" if bad == "Mbps" else "bps")
            add("data_rate", p["i"], m.start(1), m.end(1), fix, f"Rules: data rates are written {fix} here"
                + (", one way through the draft." if ";" in str(rate_value) else "."))


# symbols written in capitals that are never an acronym, so their case is fixed (5 KG to 5 kg); CM, MM, KM, DB, KW and KV
# are left, since a draft writes them for configuration management, millions, a database and the like
CAPS_SYMBOLS = {"KHZ", "MHZ", "GHZ", "THZ", "HZ", "KG", "KWH", "MBPS", "GBPS", "KBPS", "DBM", "DBI", "DBW", "KPA", "MPA"}

WORDS_FOR_PLAIN = {"km": "kilometers", "kg": "kilograms", "cm": "centimeters", "mm": "millimeters", "kHz": "kilohertz",
                   "MHz": "megahertz", "GHz": "gigahertz", "dB": "decibels", "kW": "kilowatts", "ms": "milliseconds",
                   "Mbps": "megabits per second", "Gbps": "gigabits per second"}


def unit_minors(alltext):
    """{symbol: (the way used less, the way used more)} for each unit written both as a symbol and in words."""
    out = {}
    for sym, words in WORDS_FOR.items():
        n_sym = len(re.findall(r"(?<=\d)[ \u00a0]?" + re.escape(sym) + r"\b", alltext))
        n_word = len(re.findall(r"\b" + words + r"\b", alltext))
        if n_sym and n_word:
            out[sym] = (WORDS_FOR_PLAIN[sym], sym) if n_sym >= n_word else (sym, WORDS_FOR_PLAIN[sym])
    return out


def rate_minor(alltext, value):
    """The data-rate form to flag: the one Rules does not allow, or with both allowed, the one used less."""
    allowed = [x.strip() for x in str(value or "Mbps").split(";") if x.strip()] or ["Mbps"]
    n_bps = len(re.findall(r"(?<=\d)[ \u00a0]?[MGk]bps\b", alltext))
    n_bs = len(re.findall(r"(?<=\d)[ \u00a0]?[MGk]b/s\b", alltext))
    if len(allowed) == 1:
        return ("Mb/s" if allowed[0] == "Mbps" else "Mbps") if (n_bs if allowed[0] == "Mbps" else n_bps) else ""
    if n_bps and n_bs:
        return "Mb/s" if n_bps >= n_bs else "Mbps"
    return ""


# ------------------------------------------------------------------ the review
def review(paras, sheet, acronyms, on, add):
    values = (sheet or {}).get("values") or {}
    words = _words()
    kept = _sheet_forms(sheet)
    body = [p for p in paras if p["text"].strip()]
    running = "\n".join(p["text"] for p in body if _running(p))
    minors = unit_minors(running) if on("unit_mixed") else {}
    rate = rate_minor(running, values.get("data_rate")) if on("data_rate") else ""
    for p in body:
        prefixes(p, on, add, values.get("prefix_closed") or "Closed", words, kept)
        compounds(p, on, add, kept)
        units(p, on, add, minors, rate, values.get("data_rate") or "Mbps")
    lists(paras, on, add, values.get("list_punct") or "Period only on sentences")
