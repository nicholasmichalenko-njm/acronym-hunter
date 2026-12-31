"""The Submission Check's three sections he asked for (4.92.0; section 2 of
claude/stationkeeper-submission-check-one-report-direction-2026-11-25.md): Deliverables, for the whole effort, which
leads the report; and, for each volume, Outline (its headings against our outline: missing, added, renamed, out of
order) and Template (the template the volume was picked to start from: its starting pages there and in order, no style
in use the template does not have). Never a false pass: no deliverables list, no outline or no template picked is Needs
a person. Reads only; nothing is changed, and a deliverable's state is not set from here. Rules only (No AI); nothing
leaves the PC.

deliverables(rec, lib, folder, vols, effort_folder) -> a report in finalcheck's shape, "lead": True
volume_lines(volume, ctx) -> the Outline and Template lines of one volume (ctx: matrix, n_volumes, templates, std)
NAMES: the three checks' one plain name each, and whether the macros could carry it (UX decisions 121, 276, 277)."""
import difflib, functools, os, re

PASS, FAIL, HUMAN = "Pass", "Fail", "Needs a person"
LEAD = "Deliverables"
NAMES = {"Deliverables": ("Deliverables", "app only"),            # the list is the app's; the macros have none
         "Outline": ("Outline", "both sides, once the macros read the outline workbook"),
         "Template": ("Template", "both sides, once the macros read which template a volume started from")}
WORDISH = (".docx", ".docm", ".dotx")
FRONT = {"table of contents", "contents", "acronyms", "acronym list", "list of figures", "list of tables", "figures", "tables",
         "acronyms and abbreviations", "abbreviations", "list of acronyms"}
_NUM = re.compile(r"^\s*((?:[A-Za-z]{1,2}[.\-])?\d+(?:\.\d+)*|[A-Z]\.\d+(?:\.\d+)*)[.)]?\s+")


def _line(section, check, status, detail="", open=""):
    return {"section": section, "check": check, "status": status, "detail": detail, "open": open}


def _norm(t):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).split())


def _few(items, k=5):
    items = list(items)
    return "; ".join(items[:k]) + (" ..." if len(items) > k else "")


def _n(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


# ------------------------------------------------------------------ Deliverables, for the whole effort
def _marks(path):
    """(tracked changes, comments) in a Word file, or None when it cannot be read."""
    try:
        import leftovers as LO
        c = LO.check(path)["counts"]
        return c.get(LO.TRACKED, 0), c.get(LO.COMMENT, 0)
    except Exception:  # noqa: BLE001
        return None


def _outside(path, effort_folder):
    """True when the file is kept outside the effort's folder (nothing said when the folder is not known)."""
    if not path or not effort_folder:
        return False
    try:
        a, b = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(effort_folder))
        return os.path.commonpath([a, b]) != b
    except ValueError:
        return True


def _one(d, lib, folder, vols, effort_folder, sent=None):
    import delivnext as DN
    k = DN.kind_key(d)
    nx = DN.next_of(d, lib, folder)
    sec = DN.NAME.get(k) or "Other deliverables"
    name = d.get("name") or "Deliverable"
    cust, cpath = DN._latest_path(lib, d.get("doc_id"))
    ours, opath = DN._latest_path(lib, d.get("our_doc"))
    if ours is None and d.get("file"):
        opath = d["file"]

    def out(status, detail):
        return _line(sec, name, status, detail, "deliverables")

    def away(path):
        return " It is kept outside the effort's folder." if _outside(path, effort_folder) else ""

    if k == "write":
        import subreq as SR
        want = [name, d.get("volume") or ""]
        got = next((v for v in vols if any(w and (_norm(w) == _norm(v["name"]) or _norm(w) in _norm(v["name"]) or _norm(v["name"]) in _norm(w)
                                                    or SR.match_volume(w, v["name"])) for w in want)), None)
        if got is None and opath and os.path.isfile(opath):
            return out(HUMAN, f"Its file is {os.path.basename(opath)}, but no volume in this report is this document. More > Add volumes... adds its Word file.")
        if got is None:
            return out(FAIL, "No Word file for it in this report. More > Add volumes... adds it.")
        if not os.path.isfile(got["docx"]):
            return out(FAIL, f"{os.path.basename(got['docx'])} is not where it was added from.")
        return out(PASS, f"Checked below as {got['name']}.")
    import ourcopy as OC
    st = OC.state(lib, ours) if OC.link(ours) else ""                # 4.377.0: our copy of the customer's file is what goes back
    newer = " " + OC.newer_words(lib, ours) + "." if st and OC.newer_words(lib, ours) else ""
    if k == "form" and ours is not None:
        if not opath or not os.path.isfile(opath):
            return out(FAIL, f"{ours.get('name', 'Its file')} is not where Documents keeps it.")
        word = DN.copy_of(opath, folder) if os.path.splitext(opath)[1].lower() in DN.PDFISH else ""
        if st == "same" and not word:
            return out(HUMAN, f"{os.path.basename(opath)} is as it arrived: nothing is filled in yet." + newer + away(opath))
        if st == "work":
            return out(HUMAN if newer or away(opath) else PASS, f"{os.path.basename(opath)} has changed since the blank arrived." + newer + away(opath))
        return out(HUMAN, f"Whether {os.path.basename(word or opath)} is filled in cannot be told from the file. Open the form and look." + newer + away(opath))
    if k in ("form", "redline"):
        what = "form" if k == "form" else "document to redline"
        if cust is None:
            return out(FAIL, f"No file yet: the customer's {what} is not attached.")
        if not cpath or not os.path.isfile(cpath):
            return out(FAIL, f"{cust.get('name', 'Its file')} is not where Documents keeps it.")
        st = None
        if k == "redline":                                       # 4.354.0 (RL-A): the copy to send is its file
            import redlinedeliv as RV
            st = sent(cust.get("name", "")) if sent is not None else None
            if opath:
                if not os.path.isfile(opath):
                    return out(FAIL, f"{os.path.basename(opath)} is not where it was made. Export it again in Redlining.")
                fine, said = RV.look(opath, st)
                return out(PASS if fine and not away(opath) else HUMAN, said + away(opath))
            got = RV.none_yet(st, cpath.lower().endswith((".xls", ".xlsx", ".xlsm")))
            if got is not None:
                return out(FAIL if got[0] else HUMAN, got[1])
        work = cpath
        if os.path.splitext(cpath)[1].lower() in DN.PDFISH:
            work = DN.copy_of(cpath, folder)
            if not work or not os.path.isfile(work):
                if k == "form":
                    return out(HUMAN, f"{cust.get('name', '')} is a PDF with no Word file made of it. Whether it is filled in cannot be told." + away(cpath))
                return out(FAIL, f"No Word file made of {cust.get('name', '')} yet, so nothing is redlined.")
        if k == "redline":
            m = _marks(work) if os.path.splitext(work)[1].lower() in WORDISH else None
            if m is None:
                return out(HUMAN, f"{os.path.basename(work)} could not be read for tracked changes." + away(work))
            if not (m[0] or m[1]):
                return out(HUMAN, f"{os.path.basename(work)} has no tracked change or comment in it yet." + away(work))
            return out(HUMAN, f"{os.path.basename(work)} holds {_n(m[0], 'tracked change')} and {_n(m[1], 'comment')}. Export to Word in "
                              "Redlining makes the copy to send." + away(work))
        blank = ((cust.get("versions") or [{}])[-1]).get("sha256", "")
        if work == cpath and blank:
            try:
                import docversions as DV
                same = DV.sha256_cached(work) == blank
            except Exception:  # noqa: BLE001
                same = None
            if same is None:
                return out(HUMAN, f"{os.path.basename(work)} could not be read." + away(work))
            if same:
                return out(HUMAN, f"{os.path.basename(work)} is as it arrived: nothing is filled in yet." + away(work))
            return out(PASS, f"{os.path.basename(work)} has changed since the blank arrived." + away(work))
        return out(HUMAN, f"Whether {os.path.basename(work)} is filled in cannot be told from the file. Open the form and look." + away(work))
    if ours is None and not opath and cust is None:                  # a File We Submit, or a kind from before the four
        return out(FAIL, "No file yet.")
    path = opath or cpath
    if not path or not os.path.isfile(path):
        return out(FAIL, f"{os.path.basename(path) if path else 'Its file'} is not where Documents keeps it.")
    if st == "same":                                                 # Send As Is: as the customer sent it is what is meant
        return out(HUMAN if newer or away(path) else PASS, f"{os.path.basename(path)} is the same as the customer sent it, to send as is." + newer + away(path))
    if newer:
        return out(HUMAN, f"File is here: {os.path.basename(path)}." + newer + away(path))
    return out(HUMAN if away(path) else PASS, f"File is here: {os.path.basename(path)}." + away(path))


def deliverables(rec, lib=None, folder="", vols=(), effort_folder="", sent=None):
    """The report's leading part: one line per deliverable on the list, under its kind. sent: redlinework.sent, what Redlining
    knows of a document's last copy to send (4.354.0)."""
    import deliverables as DL
    lines = []
    try:
        items = list(DL.items(rec)) if rec is not None else []
    except Exception:  # noqa: BLE001
        items = []
    if not items:
        lines.append(_line(LEAD, "The deliverables list", HUMAN, "No deliverable is on the list yet. Shred > Deliverables marks what the "
                           "customer asks us to send.", "deliverables"))
    for d in items:
        try:
            lines.append(_one(d, lib, folder, list(vols), effort_folder, sent))
        except Exception as e:  # noqa: BLE001
            lines.append(_line(LEAD, d.get("name") or "Deliverable", HUMAN, f"Not checked ({type(e).__name__}).", "deliverables"))
    counts = {s: sum(1 for x in lines if x["status"] == s) for s in (PASS, FAIL, HUMAN, "Needs the PDF")}
    return {"volume": LEAD, "docx": "", "pdf": "", "whole": True, "lead": True, "lines": lines, "counts": counts}


# ------------------------------------------------------------------ which volume of the outline a file is
def volume_for(name, names, n_volumes=1):
    """The outline volume a report volume (a file's name) is, or None when its name does not say."""
    import subreq as SR
    a = _norm(name)
    for k in names:
        b = _norm(k)
        if a and b and (a == b or a in b or b in a or SR.match_volume(k, name)):
            return k
    at = SR.volume_key(re.sub(r"[_.]+", " ", name or "")) or ""     # 4.312.0 (G2): "Vol I" is "L.5 Volume I: Technical"
    nums = [k for k in names if re.match(r"Volume ", SR.volume_key(k)) and SR.match_volume(SR.volume_key(k), name)]
    if len(nums) == 1:
        return nums[0]
    word = re.sub(r" volume$", "", at, flags=re.I).casefold() if at and not at.startswith("Volume ") else ""
    titled = [k for k in names if word and re.search(rf"\b{re.escape(word)}\b", k.casefold())]
    if len(titled) == 1:
        return titled[0]
    return names[0] if len(names) == 1 and n_volumes == 1 else None


def _headings(path):
    """[(level, text, tag)] the Word file's headings in order, the front matter's own (contents, acronyms) left out unless
    one is tagged. tag: the outline heading it is (sectiontags), or "". And {outline heading: [places]}, for a tag that covers
    several of them, none with its words."""
    import setupread as SR_
    paras, _pages = SR_.paragraphs(path)
    out, doubt = [], {}
    for p in paras:
        t = " ".join((p["text"] or "").split())
        s = (p["style"] or "")
        if t and p["tag"]:                                       # 4.353.0 (HT-2): ours, whatever its style came to be
            m = re.match(r"(?:appendix )?heading\s+(\d)", s, re.I)
            out.append((p["outline"] + 1 if p["outline"] is not None else int(m.group(1)) if m else 1, t, p["tag"]))
            continue
        if not t or s.lower() in ("title", "toc heading") or s.lower().startswith("toc"):
            continue
        lvl = p["outline"] + 1 if p["outline"] is not None else None
        m = re.match(r"heading\s+(\d)", s, re.I)
        if lvl is None and m:
            lvl = int(m.group(1))
        if lvl is None or _norm(t) in FRONT:
            continue
        for oid in p["maybe"]:
            doubt.setdefault(oid, []).append(len(out))
        out.append((lvl, t, ""))
    return out, doubt


def _strip(t):
    return _norm(_NUM.sub("", t or "", 1))


def _is(ht, lab, title):
    """Whether a file heading reads as an outline heading does; its number alone may differ."""
    return _norm(ht) == _norm(lab) or _strip(ht) == _norm(title) or _norm(ht) == _norm(title)


# 4.361.0 (G2 of the pressure test, W14): before a section is called missing, the other volumes are looked in
_EVERYWHERE = {"introduction", "overview", "summary", "executive summary", "purpose", "scope", "background", "general", "references", "conclusion"}


def _wanted(M, key, entries):
    """[(level, label, number, title, id)] a volume's sections; the heading that starts the volume is its name, not one."""
    import compliance as C
    got = [(o.get("level", 1), C.outline_label(o), o.get("num") or "", o.get("title") or "", o.get("oid") or "") for o in entries]
    return [w for w in got if _norm(w[1]) and w[1] != key]


@functools.lru_cache(maxsize=64)
def _heads(path, _saved):
    return tuple(t for _l, t, _tag in _headings(path)[0])


def _elsewhere(M, groups, key, volume, ctx):
    """({section of this volume: the volume that has it instead}, {heading of this volume: the volume of our outline that asks for
    it}). Only a heading that is not the holding volume's own counts, and only when the volume that asks has none."""
    here, there, read = {}, {}, []
    for v in ctx.get("volumes") or ():
        try:
            k = volume_for(v.get("name") or "", list(groups), ctx.get("n_volumes", 1))
            hs = _heads(v["docx"], os.path.getmtime(v["docx"]))
        except Exception:  # noqa: BLE001  a file that is gone or cannot be read has its own line
            continue
        own = _wanted(M, k, groups[k]) if k else []
        read.append((v, k, hs, [h for h in hs if not any(_is(h, w[1], w[3]) for w in own) and _strip(h) not in _EVERYWHERE]))
    has = lambda k, w: any(_is(h, w[1], w[3]) for _v, kk, hs, _s in read if kk == k for h in hs)
    for w in _wanted(M, key, groups.get(key) or ()):
        v = next((v for v, k, _hs, spare in read if k != key and any(_is(h, w[1], w[3]) for h in spare)), None)
        if v is not None:
            here[w[1]] = v["name"]
    for v, k, _hs, spare in read:
        if v.get("docx") != volume.get("docx"):
            continue
        for kk in groups:
            for w in _wanted(M, kk, groups[kk]) if kk != k else ():
                h = next((h for h in spare if _is(h, w[1], w[3])), None)
                if h is not None and not has(kk, w):
                    there.setdefault(h, kk)
    return here, there


def _asked(there):
    return _few([f"“{h}” is asked for in {k}" for h, k in there.items()])


def outline_lines(volume, ctx):
    import setupdoc as SD
    S, CHECK = "Outline", "Headings match our outline"
    M = ctx.get("matrix")
    docx = volume.get("docx") or ""
    if M is None or not getattr(M, "outline", None):
        return [_line(S, CHECK, HUMAN, "No outline in this effort yet.", "outline")]
    if not docx or not os.path.isfile(docx):
        return [_line(S, CHECK, HUMAN, "No Word file for this volume.")]
    groups = dict(SD.volume_groups(M))
    key = volume_for(volume.get("name") or "", list(groups), ctx.get("n_volumes", 1))
    if key is None:
        return [_line(S, CHECK, HUMAN, "Which volume of our outline this file is cannot be told from its name ("
                      + ", ".join(groups) + ").", "outline")]
    want = _wanted(M, key, groups[key])
    here, there = _elsewhere(M, groups, key, volume, ctx)
    if not want:
        return [_line(S, CHECK, FAIL if there else HUMAN, (f"In the wrong volume: {_asked(there)}. " if there else "") + f"{key} has no heading in our outline yet.", "outline")]
    try:
        have, doubt = _headings(docx)
    except Exception as e:  # noqa: BLE001
        return [_line(S, CHECK, HUMAN, f"The Word file's headings could not be read ({type(e).__name__}).")]
    deep = max(w[0] for w in want)
    used, at = set(), {}
    named = {}                                                      # 4.353.0 (HT-2): by its hidden tag first; one from another effort says nothing
    for j, (_hl, _ht, tag) in enumerate(have):
        named.setdefault(tag, j)
    for i, (_l, _lab, _num, _title, oid) in enumerate(want):
        if oid and oid in named:
            at[i] = named[oid]; used.add(named[oid])
    tagged = set(at)
    for i, (_l, lab, _num, title, _oid) in enumerate(want):          # then each outline heading, the first file heading that is it
        if i in at:
            continue
        for j, (_hl, ht, _tag) in enumerate(have):
            if j in used:
                continue
            if _is(ht, lab, title):
                at[i] = j; used.add(j)
                break
    unsure = []                                                      # a tag over several headings, none with its words: said, never guessed
    for i, w in enumerate(want):
        js = [j for j in doubt.get(w[4], []) if j not in used] if i not in at else []
        if len(js) == 1:                                             # the others are sections of ours, or were no headings
            at[i] = js[0]; tagged.add(i)
        elif js:
            unsure.append((i, js))
        used.update(js)
    renamed = [(i, have[at[i]][1]) for i in sorted(tagged) if not _is(have[at[i]][1], want[i][1], want[i][3])]
    for i, (_l, lab, num, title, _oid) in enumerate(want):           # same number, or nearly the same words, under another name
        if i in at or i in dict(unsure):
            continue
        for j, (_hl, ht, _tag) in enumerate(have):
            if j in used:
                continue
            m = _NUM.match(ht)
            same_num = bool(num) and m is not None and m.group(1).strip(".").lower() == num.strip(".").lower()
            if same_num or difflib.SequenceMatcher(None, _norm(title), _strip(ht)).ratio() >= 0.75:
                renamed.append((i, ht)); at[i] = j; used.add(j)
                break
    missing = [want[i][1] for i in range(len(want)) if i not in at and i not in dict(unsure)]
    first = min(at.values()) if at else len(have)
    added = [ht for j, (hl, ht, _tag) in enumerate(have) if j not in used and j > first and hl <= deep]
    seq = sorted(at.items(), key=lambda x: x[1])                      # in the file's order: the outline places they hold
    keep = _rising([i for i, _j in seq])
    away = [i for i, _j in seq if i not in keep]
    import sectionaccept as SA                                       # 4.353.0 (HT-3): Accept or Keep Ours, for a tagged one
    rows = SA.rows(want, have, at, tagged, away, [i for i, _ht in renamed], ctx.get("outline_kept") or {}, _NUM)
    ours = {r["oid"]: r for r in rows if r["kept"]}
    fix = [r["ours"] + (f" reads “{r['draft']}”" if r["what"] != SA.MOVED else "") + (" is out of order" if r["what"] == SA.MOVED else
           " and is out of order" if r["what"] == SA.BOTH else "") for r in rows if r["kept"]]
    said = lambda i: want[i][4] in ours
    renamed = [f"{want[i][1]} reads “{ht}”" for i, ht in sorted(renamed) if not said(i)]
    with_it = {k for i in away if said(i) for k in SA.under(want, i)}
    moved = [want[i][1] for i in away if not said(i) and i not in with_it]
    bits = []
    away_ = [m for m in missing if m in here]
    missing, added = [m for m in missing if m not in here], [h for h in added if h not in there]
    if away_:
        bits.append("In another volume: " + _few([f"{m} is in {here[m]}" for m in away_]))
    if there:
        bits.append("In the wrong volume: " + _asked(there))
    if missing:
        bits.append("Not in the volume: " + _few(missing))
    if unsure:
        bits.append("Not sure which heading is ours: " + _few([f"{want[i][1]} is " + " or ".join(f"“{have[j][1]}”" for j in js) for i, js in unsure]))
    if renamed:
        bits.append("Renamed: " + _few(renamed))
    if moved:
        bits.append("Out of order: " + _few(moved))
    if fix:
        bits.append("To fix in the draft: " + _few(fix))
    if added:
        bits.append("Not in our outline: " + _few(added))
    if bits:
        ln = _line(S, CHECK, FAIL, ". ".join(bits) + ".", "outline")
        return [dict(ln, sections=rows) if rows else ln]
    return [_line(S, CHECK, PASS, f"{_n(len(want), 'heading')} of {key}, each in the volume by its name and in our order.", "outline")]


def _rising(seq):
    """The members of the longest rising run of seq (the headings that are in order; the rest moved)."""
    best = []
    tails = []
    for x in seq:
        cur = max((t for t in tails if t[-1] < x), key=len, default=[]) + [x]
        tails.append(cur)
        if len(cur) > len(best):
            best = cur
    return set(best)


# ------------------------------------------------------------------ Template
def _page_words(path):
    """A starting page's own fixed words: its paragraphs of two words or more that are not a fill-in."""
    import setupread as SR_
    out = []
    for p in SR_.paragraphs(path)[0]:
        t = _norm(p["text"])
        if len(t) >= 8 and len(t.split()) >= 2 and "[" not in p["text"] and "<" not in p["text"] and t not in out:
            out.append(t)
    return out[:6]


def template_lines(volume, ctx):
    import setupdoc as SD
    S = "Template"
    M = ctx.get("matrix")
    docx = volume.get("docx") or ""
    names = [n for n, _e in SD.volume_groups(M)] if M is not None and getattr(M, "outline", None) else []
    picks = ctx.get("templates") or {}
    key = volume_for(volume.get("name") or "", names or list(picks), ctx.get("n_volumes", 1))
    t = picks.get(key) if key else None
    if t is None:
        return [_line(S, "The volume's template", HUMAN, "No template is picked for this volume, so there is none to check it against. "
                      "Setup > Templates for the volumes picks one.", "setups")]
    if not docx or not os.path.isfile(docx):
        return [_line(S, "The volume's template", HUMAN, "No Word file for this volume.")]
    if not t.get("path") or not os.path.isfile(t["path"]):
        return [_line(S, "The volume's template", HUMAN, f"The file of {t.get('name', 'its template')} is gone: make the template again.", "setups")]
    import setupread as SR_
    lines = []
    try:
        paras, _p = SR_.paragraphs(docx)
    except Exception as e:  # noqa: BLE001
        return [_line(S, "The volume's template", HUMAN, f"The Word file could not be read ({type(e).__name__}).")]
    body = [_norm(p["text"]) for p in paras]
    starts = list(t.get("starts") or [])
    if not starts:
        lines.append(_line(S, "Starting pages", PASS, f"{t['name']} starts with no pages of its own.", "setups"))
    else:
        gone, unknown, where = [], [], []
        for _kind, path, name in starts:
            try:
                words = _page_words(path)
            except Exception:  # noqa: BLE001
                words = []
            if not words:
                unknown.append(name)
                continue
            hits = [next((i for i, b in enumerate(body) if w in b), None) for w in words]
            found = [h for h in hits if h is not None]
            if len(found) * 2 < len(words):
                gone.append(name)
            else:
                where.append((min(found), name))
        order = [n for _i, n in where]
        swapped = [n for (i, n), k in zip(where, range(len(where))) if any(i < j for j, _m in where[:k])]
        if gone or swapped:
            lines.append(_line(S, "Starting pages", FAIL, ". ".join(b for b in (("Not found: " + _few(gone)) if gone else "",
                                                                                 ("Out of the template's order: " + _few(swapped)) if swapped else "") if b) + ".", "setups"))
        elif unknown:
            lines.append(_line(S, "Starting pages", HUMAN, "Cannot be told from its words (a page of pictures or fill-ins): " + _few(unknown)
                               + (". Found, in order: " + ", ".join(order) if order else "") + ".", "setups"))
        else:
            lines.append(_line(S, "Starting pages", PASS, f"{', '.join(order)}: each is there, in {t['name']}'s order.", "setups"))
    base = {s.lower() for s in SR_.baseline(ctx.get("std"), t["path"], M)}
    extra = {}
    for p in paras:
        if not (p["text"] or "").strip():
            continue
        for s in p["styles_used"]:
            if s and s.lower() not in base:
                extra[s] = extra.get(s, 0) + 1
    if extra:
        top = sorted(extra.items(), key=lambda x: (-x[1], x[0]))
        lines.append(_line(S, "Styles in use", FAIL, f"Not in {t['name']}: " + _few([f"{s} ({_n(n, 'paragraph')})" for s, n in top]) + ".", "audit"))
    else:
        lines.append(_line(S, "Styles in use", PASS, f"Every style in use is one {t['name']} has.", "audit"))
    return lines


def volume_lines(volume, ctx=None):
    """The Outline and Template lines of one volume, which lead its part of the report."""
    ctx = ctx or {}
    out = []
    for fn, sec, chk in ((outline_lines, "Outline", "Headings match our outline"), (template_lines, "Template", "The volume's template")):
        try:
            out += fn(volume, ctx)
        except Exception as e:  # noqa: BLE001
            out.append(_line(sec, chk, HUMAN, f"Not checked ({type(e).__name__})."))
    return out
