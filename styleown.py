"""A set owns its styles (4.30.2; Nicholas 2026-11-13 14:34 and 14:43). Sets are usually kinds of effort (RFPs, RFIs,
program documents), and each may hold a style of the same name with its own values. So:

- the same name with other values in two sets is two styles, one for each set; neither is "the newer version";
- an identical style used by several sets is one style, shown once with the sets that use it;
- no set holds two styles of the same name (Word does not accept that; Nicholas 18:54);
- bringing styles into a set asks only when that set already has the name with other values. The row says "Duplicate
  style with different values detected": Keep both (the file's comes in under a numbered name, Body Text 2), Replace
  (the set takes the file's) or Skip (that one is left out). Nothing is answered for the person: Bring in waits until
  each such row is answered (4.30.5; 4.30.3 offered Keep the set's / Take the file's / Keep both and a v1 / v2 switch);
- changing a style from inside a set changes it for that set only, unless the person says every set that uses it.

How it is kept does not change (templatelib's families and versions; a set lists the versions it holds), so every saved
library opens as before. A set may carry what it is used for ("used_for": a kind of effort), an optional key.
Standard library only. Rules only (No AI); nothing leaves the PC."""
import stylelib as SL

CHOICES = (("replace", "Update the style"), ("both", "Keep both"), ("skip", "Skip"))   # 4.35.1: Update is the start; nothing waits
FLAG = "Duplicate style with different values detected"
USED_FOR = ("RFP", "RFI", "Program documents", "White paper", "Other")


def fam(it):
    return it.get("family") or it["id"]


def held(lib, sid, family):
    """The versions of this style the set holds, oldest first."""
    k = lib.kit(sid) if sid else None
    out = [lib.get(i) for i in (k or {}).get("items", [])]
    return sorted((i for i in out if i is not None and fam(i) == family), key=lambda i: int(i.get("version") or 0))


def used_in(lib, iid):
    """The names of the sets that use this exact style."""
    return [k["name"] for k in SL.sets_of(lib, iid)]


def owned(lib):
    """The ids of every style version some set holds."""
    return {i for k in SL.sets(lib) for i in k.get("items", [])}


def against(lib, styles, sid=None):
    """Each style read from a file against the set it is going into (sid) and the library. Adds to stylelib.against:
    "clash" (the set's own style of that name, when it has other values), "choice" (both / replace / skip; asked only
    on a clash, and it starts unanswered) and the words for its row."""
    out = SL.against(lib, styles)
    for r in out:
        mine = r.get("mine")
        mine_fam = fam(mine) if mine else None
        own = held(lib, sid, mine_fam) if (sid and mine_fam) else []
        clash = None
        if own and not (r["state"] == "same" and any(o["id"] == mine["id"] for o in own)):
            clash = own[-1]
        r["clash"], r["choice"] = clash, ("replace" if clash else "")
        r["words"] = words(lib, r, sid)
    return out


def words(lib, r, sid=None):
    """What bringing this one in does, on its row."""
    k = lib.kit(sid) if sid else None
    here = f"{k['name']}" if k else "the set you pick"
    if r.get("clash"):
        return FLAG
    if r["state"] == "new":
        return "New: comes in" + (f", in {here}" if k else "")
    if r["state"] == "same":
        others = [n for n in used_in(lib, r["mine"]["id"]) if not k or n != k["name"]]
        return "Identical to one you have: one style" + (f", used in {', '.join(others)} too" if others else "") + ("" if k else "; it joins the set you pick")
    others = sorted({n for x in lib.items if x["kind"] == "style" and fam(x) == fam(r["mine"]) for n in used_in(lib, x["id"])})
    return ("Same name, other values: your style is updated, as its new latest version"
            + (f", for {', '.join(others)}" if others else ""))


def unanswered(rows):
    """The ticked rows that carry the flag and have no answer yet."""
    return [r for r in rows if r.get("keep") and r.get("clash") and r.get("choice") not in ("both", "replace", "skip")]


def free_name(lib, sid, name):
    """The name a style kept beside the set's own comes in under: Body Text 2, or the next number no style of the set
    and no style of the library uses."""
    taken = {lib.base_of(i).casefold() for i in lib.items if i["kind"] == "style"}
    n = 2
    while f"{name} {n}".casefold() in taken:
        n += 1
    return f"{name} {n}"


def retarget(lib, rows, sid):
    """The set picked for the import changed: every row is judged against the new set (a choice already made is kept
    where the clash is the same)."""
    for r in rows:
        before = (r.get("clash") or {}).get("id"), r.get("choice")
        mine = r.get("mine")
        own = held(lib, sid, fam(mine)) if (sid and mine) else []
        clash = None
        if own and not (r["state"] == "same" and any(o["id"] == mine["id"] for o in own)):
            clash = own[-1]
        r["clash"] = clash
        r["choice"] = (before[1] if before[0] == clash["id"] and before[1] else "replace") if clash else ""
        r["words"] = words(lib, r, sid)
    return rows


def rows(lib, sid=None, find="", shown=None):
    """The rows of the Styles list.
    In a set: one row per style the set holds; "versions" has more than one only when the set holds both.
    Every style: one row per style in use (each version some set holds) plus each name's newest when no set holds it;
    never a version switch. "earlier": the versions no row shows (reached from the row's menu)."""
    shown = shown or {}
    q = (find or "").strip().casefold()
    live = owned(lib)
    out = []
    items = [i for i in lib.items if i["kind"] == "style" and (not q or q in i["name"].casefold() or q in (i.get("summary") or "").casefold())]
    fams = {}
    for i in items:
        fams.setdefault(fam(i), []).append(i)
    for f, vers in fams.items():
        vers.sort(key=lambda i: int(i.get("version") or 0))
        if sid:
            mine = held(lib, sid, f)
            if not mine:
                continue
            pick = shown.get(f) if shown.get(f) in [x["id"] for x in mine] else mine[-1]["id"]
            out.append({"family": f, "versions": mine if len(mine) > 1 else [], "shown": pick, "earlier": []})
            continue
        used = [i for i in vers if i["id"] in live]
        top = vers[-1]
        show = used if top in used or not used else used + [top]
        if not used:
            show = [top]
        rest = [i for i in vers if i not in show]
        for i in show:
            pick = i["id"]
            if i is top and shown.get(f) in [x["id"] for x in rest]:
                pick = shown[f]                          # an earlier version opened from the menu shows in the newest's row
            out.append({"family": f, "versions": [], "shown": pick, "earlier": rest if i is top else []})
    out.sort(key=lambda r: (lib.base_of(lib.get(r["shown"])).casefold(), int(lib.get(r["shown"]).get("version") or 0)))
    return out


def source_words(lib, it, v=None, version=False):
    """Under the style's name: where it came from (and its version only where a set holds two of the name)."""
    v = v if v is not None else (lib.values(it) or {})
    bits = []
    if version:
        bits.append(f"v{int(it.get('version') or 1)}")
    if it.get("label"):
        bits.append(it["label"])
    if v.get("_made") == "app":
        bits.append("made in the app")
    elif v.get("_copy_of"):
        bits.append(f"copied from {v['_copy_of']}")
    elif str(it.get("source") or "").startswith("Added from "):          # 4.354.1: captured in Word, for this effort
        bits.append(it["source"])
    elif v.get("_from") or it.get("source"):
        bits.append(f"from {v.get('_from') or it.get('source')}")
        first = __import__("stylepull").first_from(lib, it, v)       # 4.98.0 (FS2): where the style first came from is kept
        if first:
            bits.append(f"first from {first}")
    return " · ".join(bits)


def newer(lib, sid):
    """[(the version the set holds, the Latest of that style's line)] for a set still on an earlier version (4.35.1:
    by line, so a set with its own version of a name is never told about another set's)."""
    return [(a, b) for _k, a, b in __import__("stylehistory").behind(lib, sid)]


def save(lib, iid, values, sid=None, every=True, who=None):
    """The style's form saved. 4.35.0 (ST24): one style, one history; the change is a new Latest and every set that
    uses the style gets it (sid and every are kept for callers and no longer narrow it). A set that needs a different
    look uses a copy under its own name. Returns (item, state, [names of the sets that now use it])."""
    return __import__("stylehistory").save(lib, iid, values, who=who)


def set_used_for(lib, sid, word):
    """What the set is used for (a kind of effort), or nothing."""
    k = lib.kit(sid)
    if k is None:
        return False
    word = " ".join(str(word or "").split())[:40]
    if word:
        k["used_for"] = word
    else:
        k.pop("used_for", None)
    lib.save()
    return True
