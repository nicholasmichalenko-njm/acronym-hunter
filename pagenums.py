"""Page Numbers (4.349.0, XP-2 of open item 272; claude/stationkeeper-cross-references-direction.md, "The Cross-references
window and page numbering"): what each part of a volume reads at the foot of its pages. The same values as Page Layout's
Sections in order, Heading numbering and Headers and footers, put as one person asks for them:

  parts(std)                   one row a part: its name, where it starts, how its pages count, the section number in front,
                               the mark between, where it starts again, the words before it, and a real example (4-39, I-4)
  change(std, key, what, v)    one of those, changed in std
  add_part, remove_part        a part with numbers of its own
  trouble(std, key, starts)    why a part cannot start there, in words
  pages(std), contents(std)    sample pages and the contents lines, as the volume will read
  load(place), save, reset     a Global set's, or an effort's own (setvalues.Place)

The section number is always the heading's own number, so changing how it looks changes the headings with it. Standard
library only. Rules only (No AI); nothing leaves the PC."""
import copy
import re

import effortformat as EFM
import prodrules as PRL
from prodengine.pe import pagenum as PN

COUNTS = (("", "No page number"), ("decimal", "1, 2, 3"), ("lowerRoman", "i, ii, iii"), ("upperRoman", "I, II, III"), ("upperLetter", "A, B, C"),
          ("lowerLetter", "a, b, c"))
LOOKS = (("decimal", "1, 2, 3, as in 4-39"), ("upperRoman", "I, II, III, as in I-4"), ("upperLetter", "A, B, C, as in A-1"))
MARKS = (("hyphen", "- (hyphen)"), ("enDash", "\u2013 (en dash)"), ("emDash", "\u2014 (em dash)"), ("period", ". (period)"), ("colon", ": (colon)"))
AGAIN = (("each", "At each section"), ("part", "Only where this part starts"), ("never", "Nowhere: it carries on from the part before"))
BUILT_IN = ("cover", "front", "body", "appendix", "backer", "all")
WHERE = {"TOC Heading": "The Contents heading"}
TITLES = {"cover": ("Cover",), "front": ("Contents",), "body": ("Management", "Technical"), "all": ("Management", "Technical"), "appendix": ("Resumes",),
          "backer": ("Back Cover",)}
FIRST = 3                                             # the sample's response pages start at section 3, so 4-1 is among them
KEYS = ("pagination", "heading_numbering", "hf_layouts")


# ------------------------------------------------------------------ reading
def _parts(std):
    return ((std.get("pagination") or {}).get("parts")) or []


def _part(std, key):
    return next((p for p in _parts(std) if p.get("key") == key), None)


def _level(p):
    """The heading level a part's sections start at: its section number's, its chapters', else where it starts."""
    n = p.get("numbers") or {}
    if n.get("chapter_level"):
        return int(n["chapter_level"])
    for s in (p.get("chapter_style"), (p.get("starts") or {}).get("style")):
        m = re.fullmatch(r"Heading (\d)", str(s or ""))
        if m:
            return int(m.group(1))
    return 0


def _starts(p):
    st = p.get("starts") or {}
    return "first" if st.get("first_section") else "last" if st.get("last_section") else "style:" + (st.get("style") or ", ".join(st.get("styles") or []))


def starts_words(at):
    if at in ("first", "last"):
        return "The first page" if at == "first" else "The last page"
    return WHERE.get(at[6:], at[6:] or "Not set")


def starts_choices(std, key):
    """[(id, words)] a part can start at: the headings, the contents, then the set's other styles."""
    cur = _starts(_part(std, key))
    if cur in ("first", "last"):
        return [(cur, starts_words(cur))]
    names = ["TOC Heading"] + [f"Heading {k}" for k in range(1, 10)] + ["Title"]
    names += sorted((n for n, d in (std.get("style_defs") or {}).items() if (d or {}).get("type", "paragraph") == "paragraph" and n not in names), key=str.casefold)
    if cur[6:] not in names:
        names.insert(0, cur[6:])
    return [("style:" + n, starts_words("style:" + n)) for n in names]


def trouble(std, key, starts):
    """Why a part cannot start there ("" when it can): the part before it in the volume already does."""
    p = next((p for p in _parts(std) if p.get("key") != key and _starts(p) == starts), None)
    return f"{p.get('name') or p.get('key')} starts there. Pick another place, or change that part first." if p else ""


def _footer_spots(std, key):
    """Where a part's own footer (or header) has its page number: [(the dictionary, the key of its text)]."""
    lay = (std.get("hf_layouts") or {}).get(key) or {}
    out = []
    for kind in ("footer", "header"):
        spec = lay.get(kind) or {}
        for cell in (spec.get("table") or {}).get("cells") or []:
            out += [(ln, "text") for ln in cell.get("lines") or [] if "{page}" in (ln.get("text") or "")]
        out += [(spec, s) for s in ("left", "center", "right") if "{page}" in str(spec.get(s) or "")]
    return out


_BEFORE = re.compile(r"([^{}\t|]*)\{page\}")


def _kept_whole(std, key):
    return bool(((std.get("hf_designs") or {}).get(key) or {}).get("footer"))


def _own_layout(std, key):
    """A part of his own has a header and footer of its own; one with none reads as the response's (hf._hf_build)."""
    lays = std.setdefault("hf_layouts", {})
    if key not in lays:
        lays[key] = copy.deepcopy(lays.get("body") or __import__("prodengine.pe.hf", fromlist=["x"]).DEFAULT_LAYOUTS["body"])


def before(std, key):
    spots = _footer_spots(std, key)
    m = _BEFORE.search(str(spots[0][0][spots[0][1]])) if spots else None
    return m.group(1) if m else ""


def example(std, p):
    n = p.get("numbers")
    if not n or not n.get("fmt"):
        return "None"
    if not n.get("chapter_level"):
        return PN.text(39 if n["fmt"] == "decimal" else 1, n["fmt"])
    hd = PN.heads(std)
    letters = hd.get(int(n["chapter_level"]), ("decimal",))[0].endswith("Letter")
    return PN.read(dict(n, start_at=1), 1 if letters else 39 if n["fmt"] == "decimal" else 3, 1 if letters else 4, hd)


def parts(std):
    out, hd = [], PN.heads(std)
    for p in _parts(std):
        n, lvl, at = p.get("numbers") or {}, _level(p), _starts(p)
        key = p.get("key") or ""
        whole, spots = _kept_whole(std, key), _footer_spots(std, key)
        words = starts_words(at)
        out.append({"key": key, "name": p.get("name") or key, "starts": at,
                    "starts_words": words[:1].lower() + words[1:] if words.startswith("The ") else words,
                    "fmt": n.get("fmt") or "", "section": bool(n.get("chapter_level")), "level": lvl,
                    "look": hd.get(lvl or 1, ("decimal", 1))[0], "separator": n.get("separator") or "hyphen",
                    "restart": n.get("restart") or "part", "before": before(std, key), "before_ok": bool(spots) and not whole,
                    "note": "" if not n else "This footer is kept whole, as it was built in Word. Change its words there." if whole else
                    "" if spots or key not in (std.get("hf_layouts") or {}) else "This part's footer has no page number in it. Put {page} in it on Page Layout, Headers and footers.",
                    "example": example(std, p), "own": key not in BUILT_IN})
    return out


# ------------------------------------------------------------------ changing
def _numbers(p):
    n = p.get("numbers")
    if not n:
        n = p["numbers"] = {"fmt": "decimal", "restart": "part", "start_at": 1, "chapter_level": None}
    return n


def _sections_at(p, lvl):
    p["chapter_style"] = f"Heading {lvl}"


def change(std, key, what, v):
    """One thing about a part. Returns "" or why it was not changed, in words."""
    p = _part(std, key)
    if p is None:
        return "That part is gone."
    if what == "name":
        if not str(v or "").strip():
            return "A part needs a name."
        p["name"] = str(v).strip()
    elif what == "starts":
        why = trouble(std, key, v)
        if why or not str(v).startswith("style:"):
            return why or "Pick a style."
        p["starts"] = {"style": v[6:]}
        m = re.fullmatch(r"Heading (\d)", v[6:])
        if m and (p.get("chapter_style") or (p.get("numbers") or {}).get("chapter_level")):
            _sections_at(p, int(m.group(1)))
            if (p.get("numbers") or {}).get("chapter_level"):
                p["numbers"]["chapter_level"] = int(m.group(1))
    elif what == "fmt":
        if v:
            _numbers(p)["fmt"] = v
            _own_layout(std, key)
        else:
            p["numbers"] = None
    elif what == "section":
        n = _numbers(p)
        if v:
            lvl = _level(p) or 1
            n.update({"chapter_level": lvl, "separator": n.get("separator") or "hyphen", "restart": "each"})
            _sections_at(p, lvl)
        else:
            n["chapter_level"] = None
            n.pop("separator", None)
    elif what == "look":
        _look(std, _level(p) or 1, v)
    elif what == "separator":
        _numbers(p)["separator"] = v
    elif what == "restart":
        _numbers(p)["restart"] = v
        if v == "each" and not p.get("chapter_style"):
            _sections_at(p, _level(p) or 1)
    elif what == "before":
        _own_layout(std, key)
        for d, k in _footer_spots(std, key)[:1]:
            d[k] = _BEFORE.sub(lambda _m: re.sub(r"[{}\t|]", "", str(v or "")) + "{page}", str(d[k]), count=1)
    return ""


def _look(std, lvl, fmt):
    """The headings a section number comes from, numbered another way; the levels under them keep their own part."""
    if PN.heads(std).get(lvl, ("decimal",))[0] == fmt:
        return
    hn = std.setdefault("heading_numbering", {})
    if not hn.get("on") or not hn.get("levels"):
        hn["levels"] = hn.get("levels") or copy.deepcopy(PRL.COMPANY["heading_numbering"]["levels"])
        hn["on"] = True
    for lv in hn["levels"]:
        if lv.get("style") == f"Heading {lvl}":
            lv["fmt"] = fmt


def add_part(std, after="", name="New Part"):
    """A part with numbers of its own, after the one picked. Returns its key."""
    ps = _parts(std)
    have = {p.get("key") for p in ps}
    key = next(f"part{i}" for i in range(1, 99) if f"part{i}" not in have)
    taken = {_starts(p) for p in ps}
    at = next((c for c, _w in [("style:Heading 1", ""), ("style:Title", ""), ("style:Heading 7", "")] + [(f"style:Heading {k}", "") for k in range(2, 10)]
               if c not in taken), "style:Title")
    p = {"key": key, "name": name, "starts": {"style": at[6:]}, "header": "{volume_name}", "footer_marking": True, "linked": False,
         "numbers": {"fmt": "decimal", "restart": "part", "start_at": 1, "chapter_level": None}}
    i = next((i + 1 for i, x in enumerate(ps) if x.get("key") == after), len(ps))
    while i and (ps[i - 1].get("starts") or {}).get("last_section"):
        i -= 1
    ps.insert(i, p)
    _own_layout(std, key)
    return key


def remove_part(std, key):
    if key in BUILT_IN or _part(std, key) is None:
        return False
    std["pagination"]["parts"] = [p for p in _parts(std) if p.get("key") != key]
    (std.get("hf_layouts") or {}).pop(key, None)
    return True


# ------------------------------------------------------------------ how the volume will read
def _heading(std, lvl, k, title):
    """A heading as the document shows it: 4 Technical, IV Technical, Appendix A Resumes."""
    lv = next((x for x in (std.get("heading_numbering") or {}).get("levels") or [] if x.get("style") == f"Heading {lvl}"), {})
    text = lv.get("text") or "%" + str(lvl)
    num = PN.section(lvl, k, PN.heads(std))
    if len(re.findall(r"%\d", text)) == 1:
        num = re.sub(r"%\d", num, text)
    return f"{num} {title}"


def pages(std):
    """[{"part", "heading" ("" on a page that only carries on), "number", "contents"}] for sample pages: two of each
    section, in the volume's order. contents: the number Word's table of contents shows, with no words before it."""
    out, n, count, hd = [], 0, {1: FIRST - 1}, PN.heads(std)
    for p in _parts(std):
        key, nums, lvl = p.get("key") or "", p.get("numbers") or {}, _level(p)
        titles = TITLES.get(key) or (p.get("name") or key,)
        words = before(std, key)
        for i, title in enumerate(titles):
            if lvl:
                count[lvl] = count.get(lvl, 0) + 1
            again = nums.get("restart") or "part"
            if nums and ((again == "part" and not i) or (again == "each" and (lvl or not i))):
                n = 0
            for j in range(1 if (p.get("starts") or {}).get("last_section") or key == "cover" else 2):
                n += 1
                num = PN.read(dict(nums, start_at=nums.get("start_at") if again != "never" else 1), n, count.get(int(nums.get("chapter_level") or 0), 1), hd) if nums else ""
                out.append({"part": key, "heading": "" if j else _heading(std, lvl, count[lvl], title) if lvl else title, "level": lvl,
                            "number": words + num if num else "", "contents": num})
    return out


def contents(std):
    """[(the heading, its page number)] as the table of contents will read."""
    return [(p["heading"], p["contents"]) for p in pages(std) if p["heading"] and p["level"]]


# ------------------------------------------------------------------ kept
def load(place, tid=None):
    """(the standard in view, True when an effort has page numbers of its own)."""
    cfg = place.config_dir
    with place.here():
        if place.ws is None:
            return copy.deepcopy(PRL.load(cfg)["company"]), False
        own = EFM.layer(place.ws, tid)
        return EFM.effort_std(cfg, place.ws, tid), "pagination" in own
    return None


def save(place, std, tid=None):
    cfg = place.config_dir
    with place.here():
        if place.ws is None:
            data = PRL.load(cfg)
            for k in KEYS:
                data["company"][k] = copy.deepcopy(std.get(k) or {})
            PRL.save(cfg, data)
        else:                                                # only what is not already what the effort's set gives
            base = EFM.team_std(cfg, place.ws, tid)
            lay = {k: v for k, v in EFM.layer(place.ws, tid).items() if k not in KEYS}
            lay.update(PRL.diff({k: std.get(k) or {} for k in KEYS}, {k: base.get(k) or {} for k in KEYS}))
            EFM.set_layer(place.ws, lay, tid)
    if place.ws is None:
        __import__("setvalues")._said(place)


def reset(place, tid=None):
    """An effort's page numbers back to what its set gives: the parts, how the headings are numbered, and the words before."""
    std, base = load(place, tid)[0], None
    with place.here():
        base = EFM.team_std(place.config_dir, place.ws, tid)
    for r in parts(base):
        if r["before_ok"]:
            change(std, r["key"], "before", r["before"])
    std["pagination"], std["heading_numbering"] = copy.deepcopy(base["pagination"]), copy.deepcopy(base.get("heading_numbering") or {})
    for k in [k for k in std.get("hf_layouts") or {} if k not in (base.get("hf_layouts") or {})]:
        std["hf_layouts"].pop(k)
    save(place, std, tid)
