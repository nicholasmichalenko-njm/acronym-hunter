"""Wall of Truth (3.3.0): the one approved value for every fact the proposal states more than once (cleared staff,
years supporting the customer, facility square footage, contract values, team size) and the one way to write names
and terms. Each truth has the words it appears beside in a draft; Check the drafts reads the Word drafts sentence by
sentence and lists every number beside those words that does not match, every old value still in use after the
truth changed, and every wrong form written, with the volume and section, and apart from those (4.355.0) each sentence
that gives the approved number and a different one beside the same words. 4.362.0: spelled-out numbers count too, and an
old name or value inside a draft's picture; two volumes against each other is factpairs.py, our other files factfiles.py. The Global facts (company facts for every
effort) live on the Global Wall of Truth (teamsheet.py, 4.260.0); each effort's wall lives in its record. Rules only: no AI and no ML."""
import datetime, getpass, hashlib, json, os, re, uuid, zipfile, zlib

import numwords as NW

KINDS = ("Number", "Fact", "Name", "Term")
TEAM_FILE = "wall_of_truth.json"
NEAR = 6                                     # words between a truth's context words and a number beside them
_NUM = re.compile(r"(?<![\w.$])\$?\d[\d,]*(?:\.\d+)?(?:\s?(?:%|percent\b|[KMB]\b|million\b|billion\b))?", re.I)
_SENT = re.compile(r"(?<=[.!?;])\s+(?=[A-Z0-9(\"'])")


def _now():
    return datetime.datetime.now().isoformat(timespec="minutes")


def _clean(v, n=600):
    return " ".join(str(v or "").split())[:n]


def norm_number(text):
    """'$1,200' -> '1200', '15 percent' -> '15%', '2.5M' -> '2.5m', '1.5 million' -> '1.5m'; '' when no number."""
    m = _NUM.search(text or "")
    if not m:
        return ""
    t = m.group(0).lower().replace("$", "").replace(",", "").replace(" ", "")
    t = t.replace("percent", "%").replace("million", "m").replace("billion", "b")
    t = re.sub(r"(\.\d*?)0+(?!\d)", r"\1", t)              # 4.355.0: 1.50 is 1.5
    return re.sub(r"\.(?!\d)", "", t)


def reads_as_number(text):
    """OP6 (4.261.0): whether a value is a number a draft states ("142", "$1.2M", "15 percent", "142 cleared staff"), not a
    fact written with digits: "24/7", "9:00 a.m.", "2026-12-15", "L.4.1", "5 of 7"."""
    t = _clean(text)
    m = _NUM.search(t)
    if not m:
        return False
    if re.match(r"\s*[/:\-]\s*\d|\.\d", t[m.end():]) or re.search(r"\d\s*[/:\-.]\s*$|[A-Za-z]\.$", t[:m.start()]):
        return False                                     # a ratio, a time, a date or a numbered reference
    return not re.search(r"\d", t[:m.start()] + t[m.end():])   # one number only


def _list(v):
    if isinstance(v, str):
        v = re.split(r"[,;\n]+", v)
    return [x for x in (_clean(y, 200) for y in (v or [])) if x]


# ------------------------------------------------------------------ an effort's wall, or the Global facts
def items(rec):
    return sorted((t for t in rec.data.get("truths", []) if isinstance(t, dict)), key=lambda t: (t.get("order", 0)))


def get(rec, tid):
    return next((t for t in rec.data.get("truths", []) if t.get("id") == tid), None)


def _new(label, value, kind="Number", context=(), wrong=(), owner="", source="", notes="", who=None):
    return {"id": uuid.uuid4().hex[:10], "label": _clean(label, 160), "value": _clean(value, 300),
            "kind": kind if kind in KINDS else "Fact", "context": _list(context), "wrong": _list(wrong), "old": [],
            "owner": _clean(owner, 120), "source": _clean(source, 300), "notes": _clean(notes, 600),
            "confirmed": datetime.date.today().isoformat(), "who": who or getpass.getuser(), "at": _now()}


def add(rec, label, value, kind="Number", context=(), wrong=(), owner="", source="", notes="", who=None):
    """A truth on the effort's wall; '' without both a label and a value."""
    if not _clean(label) or not _clean(value):
        return ""
    ts = rec.data.setdefault("truths", [])
    t = _new(label, value, kind, context or [_clean(label).lower()], wrong, owner, source, notes, who)
    t["order"] = 1 + max([x.get("order", 0) for x in ts] or [0])
    ts.append(t)
    rec.log("effort", f"Wall of Truth: {t['label']} = {t['value']}", ref={"truth": t["id"]}, who=who)
    rec.save()
    return t["id"]


def update(rec, tid, who=None, **fields):
    """Changes a truth. A new value keeps the one before it in "old", dated, so the check finds it still in use."""
    t = get(rec, tid)
    if t is None:
        return False
    changed = []
    for k, v in fields.items():
        if k in ("label", "value", "owner", "source", "notes"):
            v = _clean(v, 600)
            if k in ("label", "value") and not v:
                continue
        elif k == "kind":
            if v not in KINDS:
                continue
        elif k in ("context", "wrong"):
            v = _list(v)
        else:
            continue
        if t.get(k) != v:
            if k == "value":
                t.setdefault("old", []).append({"value": t["value"], "until": _now(), "who": who or getpass.getuser()})
            t[k] = v
            changed.append(k)
    if changed:
        if "value" in changed:
            t["confirmed"] = datetime.date.today().isoformat()
            rec.log("effort", f"Wall of Truth: {t['label']} now {t['value']} (was {t['old'][-1]['value']})", ref={"truth": tid}, who=who)
        else:
            rec.log("effort", f"Wall of Truth changed: {t['label']}", ref={"truth": tid}, who=who)
        rec.save()
    return bool(changed)


def confirm(rec, tid, who=None):
    """Marks a truth checked again today (its value still right)."""
    t = get(rec, tid)
    if t is None:
        return False
    t["confirmed"] = datetime.date.today().isoformat()
    rec.log("effort", f"Wall of Truth confirmed: {t['label']} = {t['value']}", ref={"truth": tid}, who=who)
    rec.save()
    return True


def remove(rec, tid, who=None):
    t = get(rec, tid)
    if t is None:
        return False
    rec.data["truths"] = [x for x in rec.data.get("truths", []) if x.get("id") != tid]
    rec.log("effort", f"Wall of Truth removed: {t['label']}", who=who)
    rec.save()
    return True


def stale(t, days=30, today=None):
    """True when the truth has not been confirmed for `days` days."""
    try:
        d = datetime.date.fromisoformat(t.get("confirmed", "")[:10])
    except ValueError:
        return True
    return ((today or datetime.date.today()) - d).days > days


# ------------------------------------------------------------------ the Global facts (this PC, before 4.260.0)
# 4.260.0 (WT4): the Global facts live on the Global Wall of Truth's Facts tab (teamsheet.py); this PC's file is read
# only to move it there once (teamsheet.move_pc_facts).
def team_load(config_dir):
    try:
        with open(os.path.join(config_dir, TEAM_FILE), encoding="utf-8") as f:
            return [t for t in (json.load(f) or {}).get("truths", []) if isinstance(t, dict) and t.get("label")]
    except (OSError, ValueError):
        return []


def team_save(config_dir, truths):
    os.makedirs(config_dir, exist_ok=True)
    p = os.path.join(config_dir, TEAM_FILE)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"truths": truths}, f, indent=1, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def to_team(config_dir, t):
    """Puts a truth in the Global facts (or updates the one with the same label). Returns True when it changed."""
    team = team_load(config_dir)
    keep = {k: t.get(k) for k in ("label", "value", "kind", "context", "wrong", "source", "notes")}
    keep["confirmed"] = t.get("confirmed", datetime.date.today().isoformat())
    hit = next((x for x in team if x["label"].casefold() == t["label"].casefold()), None)
    if hit is not None and all(hit.get(k) == v for k, v in keep.items()):
        return False
    if hit is not None:
        hit.update(keep)
    else:
        team.append(keep)
    team_save(config_dir, team)
    return True


def from_team(rec, config_dir, who=None):
    """Adds the Global facts this effort does not have yet (by label). Returns how many."""
    have = {t["label"].casefold() for t in items(rec)}
    n = 0
    for x in team_load(config_dir):
        if x["label"].casefold() in have:
            continue
        if add(rec, x["label"], x.get("value", ""), x.get("kind", "Fact"), x.get("context", []), x.get("wrong", []),
               source=x.get("source", "") or "Global facts", notes=x.get("notes", ""), who=who):
            n += 1
    return n


# ------------------------------------------------------------------ the drafts
def sentences(text):
    return [s.strip() for s in _SENT.split(text or "") if s.strip()]


def _words(s):
    return [(m.start(), m.end()) for m in re.finditer(r"\S+", s)]


def _near_places(sentence, phrase):
    """Numbers within NEAR words of the phrase in the sentence: [(words away, normalized, as written, start, end)], nearest first."""
    low = sentence.lower()
    words = _words(sentence)
    out = []
    for m in re.finditer(r"\b" + re.escape(phrase.lower()) + r"\b", low):
        wi = next((k for k, (a, b) in enumerate(words) if a <= m.start() < b), None)
        if wi is None:
            continue
        we = next((k for k, (a, b) in enumerate(words) if a < m.end() <= b), wi)
        for n in _NUM.finditer(sentence):
            ni = next((k for k, (a, b) in enumerate(words) if a <= n.start() < b), None)
            if ni is None:
                continue
            dist = (wi - ni) if ni < wi else (ni - we) if ni > we else 0
            if 0 <= dist <= NEAR:
                out.append((dist, norm_number(n.group(0)), n.group(0).strip(), n.start(), n.end()))
        for a, b, n in NW.spelled(sentence):             # 4.362.0: "four ground sites", only when it counts these very words
            between = sentence[b:m.start()].split()
            if b < m.start() and len(between) < 4 and all(w.isalpha() and w.lower() not in _STOP for w in between):
                out.append((len(between) + 1, n, sentence[a:b], a, b))
    out.sort()
    return out


def _near_numbers(sentence, phrase, want=""):
    """[(normalized, as written)] of the numbers near the phrase, nearest first. want: the approved number, normalized;
    a year or a reference is left out unless it is that number, or that number is itself a year."""
    year = re.fullmatch(r"(?:19|20)\d\d", want)
    return [(n, w) for _d, n, w, a, _b in _near_places(sentence, phrase) if n == want or year or not _aside(sentence, w, a)]


_REFERS = re.compile(r"\b(?:section|table|figure|fig\.|volume|vol\.|page|exhibit|appendix|attachment|phase|chapter|step|item|note)\s*$", re.I)
_STOP = {"a", "an", "and", "are", "as", "at", "by", "for", "from", "in", "is", "of", "on", "or", "our", "over", "that", "the", "to",
         "up", "was", "were", "with"}


def _units(sentence, end):
    """What a number counts: the next two words that matter after it ("kg", "pressurized"), up to a stop or another number."""
    out = set()
    for m in re.finditer(r"[^\s,;:.()]+|[,;:.()]", sentence[end:]):
        w = m.group(0).lower()
        if w in ",;:.()" or w[0].isdigit() or w[0] == "$":
            break
        if w not in _STOP:
            out.add(w)
            if len(out) == 2:
                break
    return out


def _aside(sentence, w, a):
    """Whether the number written w at place a is a year or a reference (Table 4), not a value."""
    return bool(re.fullmatch(r"(?:19|20)\d\d", w) or _REFERS.search(sentence[:a]))


def _also(sentence, phrase, want, olds):
    """4.355.0 (LU-1): the approved number stands near the words and so does a different one, and nothing says which of
    them states the fact: that other number as written, "" when there is none. A number that plainly counts something
    else ("3,500 kg across 12 racks"), a year, a reference (Table 4) and a share beside a plain number are left out."""
    near = _near_places(sentence, phrase)
    right = [x for x in near if x[1] == want]
    if not right:
        return ""
    units = set().union(*(_units(sentence, x[4]) for x in right))
    for dist, n, w, a, b in near:
        if n == want or n.endswith("%") != want.endswith("%"):
            continue
        if _aside(sentence, w, a):
            continue
        mine = _units(sentence, b)
        if n in olds or not mine or mine & units or dist <= right[0][0]:
            return w
    return ""


def _key(tid, vol, sentence):
    return hashlib.sha1(f"{tid}|{vol}|{sentence}".encode("utf-8")).hexdigest()[:12]


def case_only(wrong, right):
    """4.247.0 (WT1): True when a Never write form differs from the right one only by capitals (POP for PoP); such a form
    is matched as written, so the right one is never flagged."""
    return bool(wrong) and wrong != right and wrong.casefold() == (right or "").casefold()


def _hits(w, right, text):
    """How many times a form stands in the text by itself: not inside the right form ("Thermal Control" in "Thermal
    Control Subsystem" is right), as written when it differs from it only by capitals."""
    w, right, text = (str(x or "").replace("\u2019", "'") for x in (w, right, text))
    if case_only(w, right):
        return len(re.findall(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text))
    if w.casefold() in right.casefold():
        text = re.sub(r"(?<!\w)" + re.escape(right) + r"(?!\w)", " ", text, flags=re.I)
    return len(re.findall(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text, re.I))


def _wrong_hit(w, right, text):
    return _hits(w, right, text) > 0


# ------------------------------------------------------------------ what a fact was before (4.362.0, FE-2)
_ROLE = re.compile(r"\b(?:manager|lead|leader|director|engineer|officer|chief|head|president|deputy|investigator|scientist|architect|analyst|"
                   r"coordinator|specialist|principal|personnel|person|name of|owner|contact|pm|pi|ceo|cto|coo|cfo)\b", re.I)
_AFTER_NAME = re.compile(r",.*$|\s+(?:Jr\.?|Sr\.?|II|III|IV|Ph\.?D\.?|PMP|P\.?E\.?|MBA)$")


def _person(value):
    """The words of a person's name, without a title or what follows it; [] when it is not written as one."""
    v = _AFTER_NAME.sub("", re.sub(r"^(?:Dr|Mr|Mrs|Ms|Col|Maj|Capt|Gen|Lt)\.?\s+", "", _clean(value)))
    w = v.split()
    return w if 2 <= len(w) <= 4 and all(re.fullmatch(r"[A-Z][A-Za-z'\u2019-]*\.?", x) for x in w) and len(w[-1]) > 2 else []


def _last_name(old, t):
    """The last name of the person a fact named before, "" when the fact is not a person's or the last name is the same."""
    was, now = _person(old), _person(t["value"])
    if not was or not now or was[-1].casefold() == now[-1].casefold():
        return ""
    if not _ROLE.search(t["label"]):
        import techedit
        if was[-1].casefold() in techedit.word_list():   # an ordinary word: a product or a team, not a person
            return ""
    return was[-1]


def _before(t):
    """(the approved number or "", the numbers it was, the wordings it had) of a truth. A value is a number only for a Number
    or a Fact whose value now is one; any other is looked for as it was written."""
    want = norm_number(t["value"]) if t.get("kind") in ("Number", "Fact") else ""
    olds = {norm_number(o["value"]) for o in t.get("old", []) if want and norm_number(o["value"])} - {want}
    words = [o["value"] for o in t.get("old", []) if not (want and norm_number(o["value"])) and o["value"] != t["value"]]
    return want, olds, list(dict.fromkeys(words))


def _old_words(t, words, text):
    """[(as it was, how many)] for the wordings a fact had, a person's also last name first; then the last name alone as
    [(last name, whole name)] when the whole one is not there."""
    out, last = [], []
    for w in words:
        n = _hits(w, t["value"], text)
        who = _person(w)
        if who and _last_name(w, t):
            n += _hits(f"{who[-1]}, {who[0]}", t["value"], text)
        if n:
            out.append((w, n))
        elif _last_name(w, t) and re.search(r"(?<!\w)(?:" + re.escape(who[-1]) + "|" + re.escape(who[-1].upper()) + r")(?!\w)", text):
            last.append((who[-1], w))
    return out, last


def _last_says(last, whole, t):
    return f"last name of “{whole}”; now “{t['value']}”"


def old_uses(t, text):
    """4.362.0 (FE-2): where a passage of another file, or a picture, still has what a fact was, or a form never to write:
    [{"found", "problem", "n", "look"}]. A number that only differs is not one."""
    text = " ".join(str(text or "").split())
    want, olds, words = _before(t)
    out = [{"found": w, "problem": _says(w, t["value"]), "n": n, "look": False}
           for w in t.get("wrong", []) for n in [_hits(w, t["value"], text)] if n]
    old, last = _old_words(t, words, text)
    out += [{"found": w, "problem": f"old wording “{w}”; now “{t['value']}”", "n": n, "look": False} for w, n in old]
    out += [{"found": x, "problem": _last_says(x, w, t), "n": 1, "look": True} for x, w in last]
    if olds:
        near = [p for ph in t.get("context", []) for p in _near_places(text, ph)]
        year = re.fullmatch(r"(?:19|20)\d\d", want)     # as _near_numbers: a year or a reference (Section 4) is no old value
        hits = {p[3]: p for p in near if p[1] in olds and (year or not _aside(text, p[2], p[3]))}
        if hits:
            both = any(p[1] == want for p in near)
            w = min(hits.values())[2]
            out.append({"found": w, "problem": f"{'also gives the ' if both else ''}old value {w}; now {t['value']}", "n": len(hits), "look": both})
    return out


def old_in_name(t, *names):
    """4.362.0 (call i): what a fact was, in a file's own name ("Last_First_Resume"): as old_uses gives it."""
    _want, _olds, words = _before(t)
    said = [set(re.findall(r"[a-z0-9]+", str(n or "").casefold())) for n in names]
    split = lambda w: set(re.findall(r"[a-z0-9]+", w.casefold()))
    for w in [x for x in words + list(t.get("wrong", [])) if not case_only(x, t["value"])]:
        if split(w) and any(split(w) <= s and not split(t["value"]) <= s for s in said):
            return [{"found": w, "problem": f"old wording “{w}”; now “{t['value']}”", "n": 1, "look": False}]
    for w in words:
        last = _last_name(w, t)
        if last and any(last.casefold() in s for s in said):
            return [{"found": last, "problem": _last_says(last, w, t), "n": 1, "look": True}]
    return []


def picture_texts(path, kept=None):
    """4.247.0 (WT1): [(name, text)] for the pictures of a Word draft whose text the reader kept (picture_text.json, read
    by the acronym scan); a picture never read gives nothing. kept(key) -> text or None (default: picpool.kept); key: the
    sha1 of the picture's bytes, as picpool keeps it (4.362.0: it was another key before, so nothing was ever found)."""
    if kept is None:
        import picpool
        kept = picpool.kept
    out = []
    try:
        with zipfile.ZipFile(path) as z:
            names = sorted(n for n in z.namelist() if n.startswith("word/media/"))
            for i, n in enumerate(names, 1):
                try:
                    text = kept(hashlib.sha1(z.read(n)).hexdigest())
                except (OSError, zipfile.BadZipFile, KeyError, zlib.error):
                    continue                            # 4.355.0: this picture only, not the ones read before it
                if text and str(text).strip():
                    out.append((f"Picture {i}", " ".join(str(text).split())))
    except (OSError, zipfile.BadZipFile, KeyError):
        return []
    except Exception:                                   # noqa: BLE001  no reader signature here: no picture text
        import diag
        diag.swallowed()
    return out


def drafts_to_read(ws, M, also=()):
    """4.355.0 (LU-1): [(volume, .docx path)] the check reads: each volume's newest draft on Documents (draftvols.drafts),
    then the files in also (the Volumes folder, the deliverables) that are not one of those drafts or an earlier version."""
    if ws is None:
        return list(also)
    import draftvols as DV
    import newestdraft as ND
    rows = [r for r in DV.drafts(ws, M) if r.get("file")]
    out = [(r["volume"], r["file"]) for r in rows]
    docs, have = {r.get("doc") for r in rows}, {os.path.normcase(os.path.abspath(p)) for _v, p in out}
    lib = DV._library(ws)
    for vol, path in also:
        held = ND._held(lib, path)
        if (held and held[0]["id"] in docs) or os.path.normcase(os.path.abspath(path)) in have:
            continue
        have.add(os.path.normcase(os.path.abspath(path)))
        out.append((vol, path))
    return out


def read_drafts(drafts, labels=()):
    """4.362.0: the drafts' text, read once for the wall and for the pairs: {"parts": [(volume, {section: text})], "paras":
    the same with each paragraph on its own line, "unread": [volume]}."""
    import themes as TH
    out = {"parts": [], "paras": [], "unread": []}
    for vol, path in drafts:
        try:
            secs = TH.draft_sections(path, list(labels), "\n")
        except Exception:  # noqa: BLE001  damaged, or open in Word: said, not passed over
            out["unread"].append(vol)
            continue
        out["paras"].append((vol, secs))
        out["parts"].append((vol, {k: x.replace("\n", " ") for k, x in secs.items()}))
    return out


def check(rec, drafts, labels=(), pictures=None):
    """The findings alone (checked)."""
    return checked(rec, drafts, labels, pictures)["findings"]


def checked(rec, drafts, labels=(), pictures=None, read=None):
    """Every place a draft disagrees with the wall. drafts: [(volume, .docx path)]. Returns [{"id", "label", "value",
    "volume", "section", "sentence", "problem", "found", "key"}], the ignored ones left out. 4.247.0 (WT1): a case-only
    wrong form counts capitals, and the text kept for each draft's pictures is checked for wrong forms too ("picture":
    True); pictures: {path: [(name, text)]} given, else read with picture_texts.
    4.355.0 (LU-1): returned as {"findings", "facts": how many truths, "read": [volume], "unread": [volume] (the file could
    not be opened), "absent": [label] (found in no draft read)}. A finding with "look": True is one to look at: the sentence
    gives the approved number and a different one beside the same words.
    4.362.0 (FE-2): read: what read_drafts gave, when the drafts were read already. A picture is checked for old values and
    old wordings too, and a changed person's last name alone is one to look at."""
    ignored = set(rec.data.get("truth_ignored", []))
    read = read or read_drafts(drafts, labels)
    parts, unread, pics, absent = read["parts"], read["unread"], [], []
    for vol, path in drafts:
        if vol in unread:
            continue
        got = pictures.get(path, []) if isinstance(pictures, dict) else picture_texts(path)
        pics += [(vol, name, text) for name, text in got]
    out = []
    for t in items(rec):
        want, olds, old_text = _before(t)
        for vol, secs in parts:
            for sec, text in secs.items():
                for s in sentences(text):
                    probs, sure = [], False
                    for w in t.get("wrong", []):
                        if _wrong_hit(w, t["value"], s):
                            probs.append((_says(w, t["value"]), w))
                    old, last = _old_words(t, old_text, s)
                    probs += [(f"old wording “{w}”; now “{t['value']}”", w) for w, _n in old]
                    if want:
                        for ph in t.get("context", []):
                            near = _near_numbers(s, ph, want)
                            if not near or any(n == want for n, _w in near):
                                continue
                            n, w = near[0]
                            probs.append((f"old value {w}; now {t['value']}" if n in olds else f"says {w}; the wall says {t['value']}", w))
                            sure = True
                            break
                    said = {_last_says(x, w, t) for x, w in last}
                    probs += [(_last_says(x, w, t), x) for x, w in last]
                    if want and not sure:
                        w = next((x for x in (_also(s, ph, want, olds) for ph in t.get("context", [])) if x), "")
                        if w:
                            says = (f"also gives the old value {w}; now {t['value']}" if norm_number(w) in olds
                                    else f"also says {w}; the wall says {t['value']}")
                            said.add(says); probs.append((says, w))
                    for p, w in dict.fromkeys(probs):
                        k = _key(t["id"], vol, s)
                        if k in ignored:
                            continue
                        out.append({"id": t["id"], "label": t["label"], "value": t["value"], "volume": vol, "section": sec,
                                    "sentence": s[:600], "problem": p, "found": w, "key": k, **({"look": True} if p in said else {})})
        for vol, name, text in pics:                    # 4.247.0 (WT1): our drafts' pictures; 4.362.0: old values too
            k = _key(t["id"], vol, f"{name}|{text}")
            for u in old_uses(t, text) if k not in ignored else ():
                out.append({"id": t["id"], "label": t["label"], "value": t["value"], "volume": vol, "section": name,
                            "sentence": text[:600], "problem": "in a picture: " + u["problem"], "found": u["found"],
                            "key": k, "picture": True, **({"look": True} if u["look"] else {})})
        if not _in_drafts(t, [x for _v, secs in parts for x in secs.values()] + [x for _v, _n, x in pics]):
            absent.append(t["label"])
    return {"findings": out, "facts": len(items(rec)), "read": [v for v, _s in parts], "unread": unread, "absent": absent}


def _in_drafts(t, texts):
    """Whether any draft mentions a truth: by the words it stands beside, or for a name, a term or a fact in words by
    how it is written, rightly or wrongly."""
    words = list(t.get("context", [])) + [t["label"]]
    if t.get("kind") in ("Name", "Term") or not norm_number(t["value"]):
        words += [t["value"], *t.get("wrong", []), *(o["value"] for o in t.get("old", []))]
    seek = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(w) for w in words if w) + r")(?!\w)", re.I)
    return any(seek.search(x) for x in texts)


def _says(w, right):
    why = "; incorrect letter case" if case_only(w, right) else ""
    return f"says “{w}”; the wall says “{right}”{why}"


def ignore(rec, key, on=True):
    """Marks one finding as right as written (or not), so the next check leaves it out."""
    ig = rec.data.setdefault("truth_ignored", [])
    if on and key not in ig:
        ig.append(key)
    elif not on and key in ig:
        ig.remove(key)
    else:
        return False
    rec.save()
    return True


# ------------------------------------------------------------------ outputs
def export_word(path, rec, effort="", marking=None):
    """The wall on a page or two: what, the approved value, words to avoid, owner and when it was last confirmed."""
    import docxw
    d = docxw.Doc()
    d.marking = marking
    d.props = {"StationkeeperWallOfTruth": effort}
    d.heading(f"Wall of Truth{': ' + effort if effort else ''}", 1)
    d.para(f"The one approved way to state each of these. Updated {datetime.date.today().strftime('%B %d, %Y').replace(' 0', ' ')}. "
           "Ask the owner before writing anything different.")
    for kind in KINDS:
        ts = [t for t in items(rec) if t.get("kind") == kind]
        if not ts:
            continue
        d.heading({"Number": "Numbers", "Fact": "Facts", "Name": "Names", "Term": "Terms"}[kind], 2)
        d.table(["What", "Write it as", "Not", "Owner", "Confirmed"],
                [[t["label"], t["value"], "; ".join(t.get("wrong", []) + [o["value"] for o in t.get("old", [])]),
                  t.get("owner", ""), t.get("confirmed", "")] for t in ts], [2300, 2700, 2160, 1200, 1000])
    d.save(path)
    return path


def export_findings(path, findings, effort="", pairs=(), files=()):
    """pairs (factpairs.pairs) and files (factfiles.found) follow the findings, as on the page (4.362.0)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Wall of Truth check"
    ws.append(["Result", "Truth", "Approved", "Volume", "Section", "Problem", "Sentence"])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1E3A8A")
    for f in findings:
        ws.append(["To look at" if f.get("look") else "Disagrees", f["label"], f["value"], f["volume"], f["section"], f["problem"], f["sentence"]])
    for p in pairs:
        for s in p["sides"]:
            ws.append(["Volumes disagree", p["words"], "", ", ".join(s["volumes"]), s["section"], f"says {s['as']}", s["sentence"]])
    for f in files:
        ws.append(["In another file", ", ".join(f["labels"]), f["now"], f["name"], "", f"{f['old']}: {f['places']} place{'' if f['places'] == 1 else 's'}", f["first"]])
    for i, w in enumerate([18, 24, 18, 22, 24, 40, 90], 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    if effort:
        wb.properties.title = f"{effort} Wall of Truth check"
    wb.save(path)
    return path
