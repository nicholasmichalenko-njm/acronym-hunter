"""Pull styles from a document, the decided way (4.98.0; claude/stationkeeper-formatting-styles-first-direction.md,
step FS2; UX decisions 90, 91 and 117). What Bring in styles... offers and what each answer does:

- three groups: used in the document (ticked), custom and not used, Word's built-in and not used (91). Used means a
  paragraph, a run or a field of any story names it (the body, headers, footers, notes, comments and the Quick Parts
  gallery), or a used style is based on it, links to it or names it as its next style, so a base comes with its follower;
- a style you have under the same name with other values differs: it comes in unticked, yours beside the file's, with
  Keep mine, Take the file's as a new version, Keep both (90). Nothing of yours changes until one is answered;
- a style that differs only because the style it is based on differs is a follower: it sits under the changed style
  and changes with it; one answer on the changed style covers them (117). Values are kept as Word shows them through
  the base, so a follower is told by this: every value that differs is the base's own value, in the file and in yours;
- the Word files already in the open effort's Documents are offered first (U11: every one, by purpose). A PDF's Word
  copy is not a document of its own and is not listed.

It writes the app's library only, as 3.94.0 did (stylelib.bring_in). No shared file. Standard library only here; the
file is read by the Word engine's own reader. Rules only (No AI); nothing leaves the PC."""
import os
import re

import libstyle as LS
import stylelib as SL
import styleown as SO

GROUPS = (("used", "Used in the document"), ("custom", "Custom, not used"), ("builtin", "Word's built-in, not used"))
CHOICES = (("mine", "Keep mine"), ("replace", "Take the file's, as a new version"), ("both", "Keep both"))
CHOICE_SAYS = ("Keep mine: nothing of yours changes. Take the file's: your style gets a new latest version with the file's values; the "
               "earlier versions are kept. Keep both: the file's style comes in beside yours under a numbered name.")
WORD_FILES = (".docx", ".dotx", ".docm", ".dotm")


# ------------------------------------------------------------------ what the file uses
def facts(pkg):
    """{style name as Word shows it: {"used": bool, "custom": bool, "with": the used style that needs it or ""}} for
    every paragraph and character style of the file. Only read."""
    import prodlearn as PL
    from prodengine.engine.ops import word_ops as WO
    q, ns = WO.q, WO.NS
    root = WO.styles_root(pkg)
    by_id, name_of, default_par = {}, {}, None
    for s in root.findall("w:style", ns):
        n = s.find("w:name", ns)
        if n is None:
            continue
        sid = s.get(q("styleId"))
        by_id[sid] = s
        name_of[sid] = PL.shown_style_name(n.get(q("val")))
        if s.get(q("type")) == "paragraph" and s.get(q("default")) in ("1", "true"):
            default_par = sid
    direct, bare = set(), False
    for story in pkg.stories():
        r = pkg.tree(story)
        for tag in ("pStyle", "rStyle"):
            for el in r.iter(q(tag)):
                direct.add(el.get(q("val")))
        if not bare:
            for p in r.iter(q("p")):
                ppr = p.find(q("pPr"))
                if ppr is None or ppr.find(q("pStyle")) is None:
                    bare = True                          # a paragraph with no style named is in the default one
                    break
    if bare and default_par:
        direct.add(default_par)
    in_fields = set()
    from prodengine.engine.fingerprint import fields as _fields
    for story in pkg.stories():
        for ins in _fields(pkg.tree(story)):
            for m in re.finditer(r'STYLEREF\s+"([^"]+)"', ins, re.I):
                in_fields.add(WO.norm(m.group(1)))
            for m in re.finditer(r'\\t\s+"([^"]+)"', ins):
                in_fields.update(WO.norm(x) for x in m.group(1).split(",") if not x.strip().isdigit())
    for sid, s in by_id.items():
        n = s.find("w:name", ns)
        if WO.norm(n.get(q("val"))) in in_fields:
            direct.add(sid)
    direct &= set(by_id)
    needs, todo = {}, list(direct)
    while todo:                                           # a base, a linked style and a next style come with the one used
        sid = todo.pop()
        for tag in ("basedOn", "link", "next"):
            el = by_id[sid].find(f"w:{tag}", ns)
            other = el.get(q("val")) if el is not None else None
            if other in by_id and other not in direct and other not in needs:
                needs[other] = needs.get(sid) or name_of[sid]
                todo.append(other)
    out = {}
    for sid, s in by_id.items():
        if s.get(q("type")) not in ("paragraph", "character"):
            continue
        used = sid in direct or sid in needs
        out.setdefault(name_of[sid], {"used": used, "custom": s.get(q("customStyle")) in ("1", "true"),
                                      "with": "" if sid in direct else needs.get(sid, "")})
    return out


def read(path):
    """stylelib.read_styles with what the file uses on each style."""
    from prodengine.engine.pkg import Package
    styles = SL.read_styles(path)
    try:
        f = facts(Package.from_bytes(open(path, "rb").read(), os.path.basename(path)))
    except Exception:  # noqa: BLE001  the styles were read; without the facts every one counts as used
        import diag
        diag.swallowed()
        return styles
    for s in styles:
        s.update(f.get(s["name"], {"used": False, "custom": True, "with": ""}))
    return styles


# ------------------------------------------------------------------ each style against yours
def _differs(r):
    return bool(r.get("clash")) or r.get("state") == "variant"


def _own_diff(a, b):
    """The value names two styles differ in, a style's own three left out."""
    keys = {k for k in list(a) + list(b) if not k.startswith("_") and k not in LS.OWN and k not in LS.BLOBS}
    return {k for k in keys if not LS._same(a.get(k), b.get(k)) and (a.get(k) not in (None, "") or b.get(k) not in (None, ""))}


def _followers(lib, rows):
    by = {r["name"].casefold(): r for r in rows}
    for r in rows:
        r.pop("follows", None); r["followers"] = []
    def depth(r):
        n, seen, b = 0, {r["name"].casefold()}, by.get(str(r["values"].get("based_on") or "").casefold())
        while b is not None and b["name"].casefold() not in seen:
            n += 1; seen.add(b["name"].casefold())
            b = by.get(str(b["values"].get("based_on") or "").casefold())
        return n
    for r in sorted(rows, key=depth):                     # a base is judged before the styles that follow it
        if r.get("state") != "variant" or not r.get("mine") or r.get("clash"):
            continue
        mine = lib.values(r["mine"]) or {}
        if str(mine.get("based_on") or "").casefold() != str(r["values"].get("based_on") or "").casefold():
            continue
        diff = _own_diff(r["values"], mine)
        seen, a = {r["name"].casefold()}, by.get(str(r["values"].get("based_on") or "").casefold())
        while a is not None and a["name"].casefold() not in seen:
            seen.add(a["name"].casefold())
            if a.get("state") == "variant" and a.get("mine") and not a.get("follows"):
                break
            a = by.get(str(a["values"].get("based_on") or "").casefold())
        else:
            a = None
        if a is None or not diff:
            continue
        a_mine = lib.values(a["mine"]) or {}
        if all(LS._same(r["values"].get(k), a["values"].get(k)) and LS._same(mine.get(k), a_mine.get(k)) for k in diff):
            r["follows"] = a["name"]
    for r in rows:
        if r.get("follows"):
            by[r["follows"].casefold()]["followers"].append(r["name"])


def words(lib, r, sid=None):
    """What bringing this one in does, on its row."""
    if r.get("follows"):
        return f"Follows {r['follows']}: it changes with it"
    if r.get("differs"):
        n = len(r.get("followers") or [])
        return f"{r['name']} differs." + (f" {n} style{'s' if n != 1 else ''} that follow{'s' if n == 1 else ''} it will change with it." if n else "")
    w = SO.words(lib, r, sid)
    return w + (f". It comes with {r['with']}" if r.get("with") and r["state"] == "new" else "")


def judge(lib, styles, sid=None):
    """Each style read from a file (read) against the library and the set it goes into: its group, whether it starts
    ticked, whether it differs from yours, what it follows, and its words. A style that differs starts unticked on
    Keep mine. Styles with no facts (made by a caller) count as used."""
    rows = SO.against(lib, styles, sid)
    known = any("used" in s for s in styles)
    for r in rows:
        r["pull"] = True
        r["group"] = "used" if (r.get("used") or not known) else ("custom" if r.get("custom") else "builtin")
    return _settle(lib, rows, sid, {})


def _settle(lib, rows, sid, before):
    for r in rows:
        r["differs"] = _differs(r)
    _followers(lib, rows)
    for r in rows:
        was = before.get(r["name"])
        if r["differs"]:
            r["choice"] = was if was in dict(CHOICES) else "mine"
            r["keep"] = r["choice"] != "mine" and not r.get("follows")
        else:
            r["choice"] = ""
            if "keep_set" not in r or r["name"] in before:
                r["keep"] = r["group"] == "used"
        r["keep_set"] = True
        r["words"] = words(lib, r, sid)
    return rows


def retarget(lib, rows, sid):
    """The set picked changed: every row is judged against it. An answer already given is kept."""
    before = {r["name"]: r.get("choice") for r in rows if r.get("differs")}
    SO.retarget(lib, rows, sid)
    return _settle(lib, rows, sid, before)


def tick(rows, r, on):
    """One row ticked or not. Ticking a new style ticks the new styles it is based on (a base comes with its follower).
    Returns the names that came with it."""
    r["keep"] = bool(on)
    came = []
    if on:
        by = {x["name"].casefold(): x for x in rows}
        seen, b = {r["name"].casefold()}, by.get(str(r["values"].get("based_on") or "").casefold())
        while b is not None and b["name"].casefold() not in seen:
            seen.add(b["name"].casefold())
            if b.get("state") == "new" and not b["keep"]:
                b["keep"] = True; b["with"] = b.get("with") or r["name"]; came.append(b["name"])
            b = by.get(str(b["values"].get("based_on") or "").casefold())
    return came


def answer(lib, rows, r, choice, sid=None):
    """One style that differs answered: Keep mine leaves it out; the other two tick it."""
    if not r.get("differs") or r.get("follows") or choice not in dict(CHOICES):
        return False
    r["choice"], r["keep"] = choice, choice != "mine"
    return True


def answer_all(lib, rows, choice, sid=None):
    """Every style that differs given the same answer. Returns how many."""
    return sum(1 for r in rows if answer(lib, rows, r, choice, sid))


def summary(rows):
    """The count at the top, in words."""
    n = {k: sum(1 for r in rows if r["group"] == k) for k, _w in GROUPS}
    d = sum(1 for r in rows if r.get("differs") and not r.get("follows"))
    f = sum(1 for r in rows if r.get("follows"))
    out = f"{n['used']} used in the document"
    if d:
        out += f"; {d} differ{'s' if d == 1 else ''} from yours" + (f", with {f} that follow{'s' if f == 1 else ''}" if f else "")
    return out + f". Not used: {n['custom']} custom, {n['builtin']} of Word's built-in."


def tally(rows):
    """What Bring in would do now: {"in", "have", "take", "both", "mine"} (followers counted with their style)."""
    by = {r["name"]: r for r in rows}
    t = {"in": 0, "have": 0, "take": 0, "both": 0, "mine": 0, "follow": 0}
    for r in rows:
        if r.get("follows"):
            a = by[r["follows"]]
            t["follow"] += 1 if (a["keep"] and a["choice"] == "replace") else 0
        elif r.get("differs"):
            t[{"replace": "take", "both": "both"}.get(r["choice"], "mine")] += 1
        elif r["keep"]:
            t["have" if r["state"] == "same" else "in"] += 1
    return t


def bring(lib, rows, path, set_of=None, mode="merge", who=None):
    """The ticked styles kept (stylelib.bring_in). A follower takes the file's values when its style does, and is left
    as yours otherwise."""
    by = {r["name"]: r for r in rows}
    picks = []
    for r in rows:
        p = dict(r)
        if r.get("follows"):
            a = by[r["follows"]]
            take = bool(a["keep"]) and a["choice"] == "replace"
            p["keep"], p["choice"] = take, ("replace" if take else "mine")
        picks.append(p)
    return SL.bring_in(lib, picks, path, set_of=set_of, who=who, mode=mode)


# ------------------------------------------------------------------ where a style first came from, and the effort's files
def first_from(lib, it, values=None):
    """The file the style's first version came from, when a later version came from another ("" otherwise)."""
    fam = it.get("family") or it["id"]
    vers = [i for i in lib.items if i["kind"] == "style" and (i.get("family") or i["id"]) == fam]
    if len(vers) < 2:
        return ""
    first = min(vers, key=lambda i: int(i.get("version") or 0))
    if first["id"] == it["id"]:
        return ""
    fv = lib.values(first) or {}
    a = os.path.basename(str(fv.get("_from") or first.get("source") or ""))
    v = values if values is not None else (lib.values(it) or {})
    b = os.path.basename(str(v.get("_from") or it.get("source") or ""))
    return a if a and a != b else ""


def effort_files(doclib):
    """The Word files in the open effort's Documents: [(purpose, the document's name, its file)], by purpose then name.
    Only files that are Word files themselves and are where Documents keeps them."""
    out = []
    for d in getattr(doclib, "all", None) or []:
        vs = d.get("versions") or []
        if not vs:
            continue
        try:
            p = doclib.path_of(vs[-1])
            marks = doclib.marks_of(d)
        except Exception:  # noqa: BLE001  a record this cannot read is not offered
            continue
        if p and p.lower().endswith(WORD_FILES) and os.path.isfile(p):
            out.append((marks[0] if marks else "No purpose given", d.get("name") or os.path.basename(p), p))
    return sorted(out, key=lambda x: (x[0].casefold(), x[1].casefold()))
