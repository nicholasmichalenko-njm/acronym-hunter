"""4.269.0 (MC1, open item 214; claude/stationkeeper-decisions-macros.md, "Macro catalog: categories, and macros never
change a Global list"). Nicholas 2026-12-20 17:36 MT: "the macros fix and enforce but should not be the source of changes
to the global lists of any kind"; 17:41 MT: "Can it be strictly about the effort lists maybe?"; 17:46 MT: "I want to be
sure there is no conflict is the app is open and the macro runs. Does the app update right away too? Also can the entry
say added from Macro."; his card 18:10 MT: "On the effort at once".

Stationkeeper Macros (1.52.0) capture into the open effort only, each to its own file in the effort's Stationkeeper Data
folder (never a file of the app's, so the app may be open):
    phrases_word.json    Capture Banned Phrase      {"format": 1, "added": [{"phrase", "level", "use_instead", "why",
                                                     "document", "at"}]}
    headings_word.json   Capture Heading Numbering  {"format": 1, "added": [{"levels": [{"style", "fmt", "text",
                                                     "number_at", "text_at"}], "document", "at"}]}
    styles_word.json     Capture Styles             {"format": 1, "added": [{"name", "set", "row": {Styles tab column:
                                                     cell}, "document", "at"}]}
    parts_word.json      Save as a Quick Part       see partcapture.py (4.344.0)
take_in() puts what is new onto the effort's own set (Effort Standards: Words to avoid and fix, Heading numbering,
Styles), in use at once, each entry marked "Added from Macro, <document>, <date>". The window calls it when a page opens
and when it comes back to the front. Each capture is taken once: the workspace ("macro_capture_taken") remembers each
one taken by what it holds, not by its time, since a shared effort folder may get captures from a PC whose clock runs
behind. An entry removed in the app is not brought back. A broken file is left alone. Nothing Global is changed. Rules only; nothing leaves the PC."""
import hashlib, json, os

import diag

FILES = {"phrases": "phrases_word.json", "headings": "headings_word.json", "styles": "styles_word.json",
         "parts": "parts_word.json"}
TAKEN = "macro_capture_taken"
KEEP = 2000                     # captures remembered per file; far more than one effort makes
SAYS = "Added from Macro"


def label(a):
    """'Added from Macro, Draft 2.docx, 2026-12-21'."""
    bits = [SAYS] + [x for x in (str(a.get("document") or "").strip(), str(a.get("at") or "")[:10]) if x]
    return ", ".join(bits)


def _read(data_dir, kind):
    p = os.path.join(data_dir, FILES[kind])
    if not os.path.isfile(p):
        return []
    try:
        with open(p, encoding="utf-8-sig") as f:
            data = json.load(f)
        return [a for a in data.get("added") or [] if isinstance(a, dict)]
    except (OSError, ValueError, AttributeError):
        diag.swallowed()
        return []


def _num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return None


def add_phrase(company, a):
    """A captured phrase onto the effort's Words to avoid and fix. Returns the phrase, or "" when it is there already."""
    ph = " ".join(str(a.get("phrase") or "").split())
    if not ph:
        return ""
    banned = company.setdefault("terms", {}).setdefault("banned", [])
    if any(str(b.get("find") or "").casefold() == ph.casefold() for b in banned if isinstance(b, dict)):
        return ""
    why = " ".join(str(a.get("why") or "").split())
    if str(a.get("level") or "").casefold() == "avoid":
        why = f"Avoid. {why}".strip() if why else "Avoid"
    banned.append({"find": ph, "suggest": " ".join(str(a.get("use_instead") or "").split()), "why": why, "added": label(a)})
    return ph


def add_headings(company, a):
    """A document's heading numbering onto the effort's: each captured level replaces the level of its style, and
    heading numbering is set when fixing. Returns the styles changed."""
    import bookshape as BS
    hn = company.setdefault("heading_numbering", {})
    levels = hn.setdefault("levels", [])
    done = []
    for lv in a.get("levels") or []:
        if not isinstance(lv, dict) or not str(lv.get("style") or "").strip():
            continue
        style = str(lv["style"]).strip()
        new = {"style": style, "fmt": BS._word("fmt", str(lv.get("fmt") or "")), "text": str(lv.get("text") or ""),
               "added": label(a)}
        for k in ("number_at", "text_at"):
            if _num(lv.get(k)) is not None:
                new[k] = _num(lv.get(k))
        old = next((x for x in levels if isinstance(x, dict) and str(x.get("style") or "").casefold() == style.casefold()), None)
        if old is None:
            levels.append(dict(new, restart=0))
        else:
            old.update(new)
        done.append(style)
    if done:
        hn["on"] = True
    return done


def style_props(row):
    """A Styles tab row (the macros write its cells in the tab's forms) as the app's style values."""
    import bookshape as BS
    import standardsbook as SB
    r = {str(k): v for k, v in (row or {}).items()}
    book = {"sheets": {"Styles": [r]}, "headers": {"Styles": list(r)}}
    BS._values(book, "Styles")
    return SB._unflat(BS._props(book["sheets"]["Styles"][0], "Styles"))


def add_style(company, a):
    """A captured style onto the effort's styles. Returns its name, or "" when the effort has one of that name."""
    name = str(a.get("name") or "").strip()
    defs = company.setdefault("style_defs", {})
    if not name or any(n.casefold() == name.casefold() for n in defs):
        return ""
    props = style_props(a.get("row"))
    props["type"] = str(props.get("type") or "paragraph").lower()
    props["added"] = label(a)
    defs[name] = props
    return name


ADD = {"phrases": add_phrase, "headings": add_headings, "styles": add_style}


def mark(a):
    """A capture's own mark: the same capture always gives the same mark, another capture another."""
    return hashlib.sha1(json.dumps(a, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def waiting(data_dir, ws):
    """{kind: [captures not taken yet]}."""
    taken = dict((ws.get(TAKEN) if ws is not None else None) or {})
    out = {}
    for kind in FILES:
        seen = set(taken.get(kind) or [])
        new = [a for a in _read(data_dir, kind) if mark(a) not in seen]
        if new:
            out[kind] = new
    return out


def take_in(config_dir, data_dir, ws):
    """What the macros captured since the last time, onto the open effort's set. Returns [(kind, name)] added; [] with
    no effort open, no data folder or nothing new."""
    import effortset as ES
    if ws is None or not data_dir or not os.path.isdir(data_dir) or not ES.active():
        return []
    new = waiting(data_dir, ws)
    if not new:
        return []
    import prodrules as PRL
    data = PRL.load(config_dir)                     # the open effort's set (effortset.base)
    added, wait = [], []
    for kind, caps in new.items():
        for a in sorted(caps, key=lambda x: str(x.get("at") or "")):
            if kind == "parts":
                import partcapture as PC
                got = PC.take(config_dir, data_dir, ws, data["company"], a, label(a))
                if got is None:                         # its Word file is still on its way (a shared folder)
                    wait.append(mark(a))
            else:
                got = ADD[kind](data["company"], a)
            for n in (got if isinstance(got, list) else [got] if got else []):
                added.append((kind, n))
    if added:
        PRL.save(config_dir, data)
    taken = dict(ws.get(TAKEN) or {})
    for kind, caps in new.items():
        taken[kind] = (list(taken.get(kind) or []) + [mark(a) for a in caps if mark(a) not in wait])[-KEEP:]
    ws.set(TAKEN, taken)
    diag.activity("macro_capture_taken", n=len(added))
    return added


def says(added):
    """The window's note: '2 added from Macro: game-changing, ZZ Body.'"""
    if not added:
        return ""
    names = [n for _k, n in added]
    more = f", and {len(names) - 4} more" if len(names) > 4 else ""
    return f"{len(names)} added from Macro: {', '.join(names[:4])}{more}."
