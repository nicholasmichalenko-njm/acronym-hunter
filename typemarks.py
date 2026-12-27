"""A document's type, what the file is (4.172.0, step DH3 of the Documents hub; Nicholas 2026-12-10: "documents should be able
to be categorized by type"). 4.337.0 (step AD-1; his words of 2026-12-23: "I want default types that the app is dependent
upon to remain", "I just want to be able to add docs and label them as needed for use by the tools I decide"):

An effort has six types the app's tools know, Customer Doc, Deliverable Draft, Redline, Form to Fill In, File to Submit and
Reference, and his own labels (owntypes). A document may carry two (a customer's SOW that is also a Redline). A program
has its own short list and labels, all of them owntypes', and a program's document has one. The saved words of the six do
not change: a type is read from what a document already keeps (role matrix; draft; returns redline, fill, submit; role
context or reference), so an effort made before reads the same. An own label is "own_type" on the document, and its key
here is "own:" and the name. Effort Outline and Effort Template, which no tool ever read, are own labels of that name: a
document marked "outline" or "template" before reads as one. A program's document that carries an effort's type keeps that
word until it is changed.

A folder may give a type: a file that lands in it takes that type unless a person already gave it one. The customer's
folder has its own; any other folder has none until one is set (kept with the documents as "folder_types": {place:
type}; "" says none). DF1 (2026-12-15): a new effort's folders start with the types the tree in Settings > Folders
and file names gives them (foldercolors.seed); the four unnumbered folders a new effort got before (Drafts, To redline,
Forms and files to submit, Reference) are no longer made, and an effort that has them keeps their types (written into
folder_types once, when its documents file of format 3 or before is read: docversions.Library.load). Moving a file
later never changes its type, and a draft's volume comes from Draft Of, never from its folder.

side(lib) -> "effort" or "program"                              offered(lib) -> [(key, name)] a person can pick here
of(lib, d) -> the document's types, in the order above          names(lib, d) -> the words      matches(lib, d, key)
name(key) -> the word      key_for(lib, text) -> the key of a name picked or typed ("" for none)
set_own(lib, doc_id, name) -> the document's own label ("" takes it off); in a program it takes the place of any other
folder_type(lib, place) / gives(lib, place) / set_folder_type(lib, place, key) / moved(lib, old, new)
land(lib, d) -> the type a new document took from its folder, or ""
Rules only; nothing leaves the PC."""
import os

import owntypes as OT

TYPES = (("customer", "Customer Doc"), ("draft", "Deliverable Draft"), ("redline", "Redline"), ("fill", "Form to Fill In"),
         ("submit", "File to Submit"), ("reference", "Reference"))
NAMES = dict(TYPES)
ORDER = [k for k, _n in TYPES]
OWN = "own:"
SHORT = {"draft": "draft", "drafts": "draft", "deliverable drafts": "draft", "customer": "customer", "customer docs": "customer",       # 4.356.0 (E26):
         "customer document": "customer", "customer documents": "customer", "redlines": "redline", "references": "reference"}     # typed for one of the six
WERE = {"outline": "Effort Outline", "template": "Effort Template"}      # two marks before 4.337.0, own labels since
TONES = {"customer": "cust", "draft": "ctx", "redline": "crit", "fill": "warn", "submit": "warn", "reference": "head"}
RETURNS = ("redline", "fill", "submit")
FLAGS = ("draft", "outline", "template", "own_type")
# the four folders a new effort got from 4.171.0 to DF1, by name: an older effort's documents file keeps them (read once)
OLD_STARTERS = {"Drafts": "draft", "To redline": "redline", "Forms and files to submit": "submit", "Reference": "reference"}


def upgrade(extra):
    """A documents file of format 3 or before (DF1): a folder gave a type by its name alone (Drafts, To redline, Forms and
    files to submit, Reference); those are written into folder_types so that effort's folders give what they gave. A
    type set for one of them is kept as it was."""
    ft = dict(extra.get("folder_types") or {})
    for name, key in OLD_STARTERS.items():
        ft.setdefault(name, key)
    extra["folder_types"] = ft
    return extra


def side(lib):
    """Whose documents these are: a program's, or an effort's (read from the folder alone, as programs.holds does)."""
    import programs as PG
    import workspace as W
    root = os.path.basename(os.path.dirname(os.path.normpath(str(getattr(lib, "folder", "") or ""))))
    return "program" if root.endswith(os.path.splitext(PG.LIST_TAIL)[0] + W.DATA_SUFFIX) else "effort"


def own(name):
    return OWN + name if name else ""


def is_own(key):
    return str(key or "").startswith(OWN)


def name(key):
    """The type's word: "" for none."""
    return key[len(OWN):] if is_own(key) else NAMES.get(key or "", "")


def tone(key):
    return TONES.get(key, "req")


def known(key):
    """The key as it is used now: one of the six, an own label ("outline" and "template" are two), or "" for none."""
    if key in WERE:
        return own(WERE[key])
    return key if key in NAMES or is_own(key) and OT.clean(key[len(OWN):]) else ""


def offered(lib):
    """[(key, name)] a person can pick: the six and their own labels in an effort, the program's list in a program."""
    s = side(lib)
    return (list(TYPES) if s == "effort" else []) + [(own(n), n) for n in OT.names(s)]


def key_for(lib, text):
    """The key of a name picked or typed: a type on the list in any case (or its short name, "draft"), else a new own
    label; "" for nothing."""
    text = OT.clean(text)
    got = next((k for k, n in offered(lib) if n.casefold() == text.casefold()), "")
    got = got or (SHORT.get(text.casefold(), "") if side(lib) == "effort" else "")
    return got or own(OT.now(side(lib), text))


def of(lib, d):
    """The document's types. Reference shows only when it has no other."""
    role = lib.role_of(d)
    got = set()
    if role == "matrix":
        got.add("customer")
    if d.get("draft"):
        got.add("draft")
    got.update(k for k in lib.returns_of(d) if k in RETURNS)
    mine = [d["own_type"]] if d.get("own_type") else [WERE[k] for k in WERE if d.get(k)]
    if not got and not mine and role in ("context", "reference"):
        got.add("reference")
    return [k for k in ORDER if k in got] + [own(OT.now(side(lib), n)) for n in mine]


def names(lib, d):
    return [name(k) for k in of(lib, d)]


def matches(lib, d, key):
    """By the word: Reference on a program's list is the Reference its documents had before."""
    return name(key).casefold() in {n.casefold() for n in names(lib, d)}


def set_own(lib, doc_id, label, save=True):
    """The document's own label, or "" for none. In a program it is the document's one type, so an effort's types go.
    Returns True when it changed."""
    d = lib.doc(doc_id)
    label = OT.clean(label)
    if d is None:
        return False
    before = of(lib, d)
    for k in ("own_type", *WERE):
        d.pop(k, None)
    if label:
        d["own_type"] = label
    if side(lib) == "program":
        d.pop("draft", None); d.pop("returns", None)
        d["role"] = "reference" if label else "not_needed"
        d["role_by"] = dict(d.get("role_by") or {}, suggested=False)
    if of(lib, d) == before:
        return False
    if save:
        lib.save()
    return True


# ---------------------------------------------------------------------------------------------- a folder's type
def _kept(lib):
    return dict((getattr(lib, "extra", None) or {}).get("folder_types") or {})


def folder_type(lib, place):
    """The type this folder gives by itself: what was set for it, else the customer's folder's own."""
    kept = _kept(lib)
    if place in kept:
        return known(kept[place])
    return "customer" if place and place in _customer(lib) else ""


def gives(lib, place):
    """The type a file put in this folder takes: the folder's own, else the nearest folder above that has one. A folder
    set to none stops the search."""
    kept = _kept(lib)
    while place and not place.startswith("*"):
        if place in kept or folder_type(lib, place):
            return folder_type(lib, place)
        place = "/".join(place.split("/")[:-1])
    return ""


def _customer(lib):
    try:
        import docfolders as F
        return list(F.role_places(lib, ("customer",)))
    except Exception:  # noqa: BLE001
        return []


def set_folder_type(lib, place, key):
    """key: a type or an own label, or "" for none. Kept with the documents."""
    if not place or key and not known(key):
        return False
    kept = _kept(lib)
    kept[place] = key
    lib.extra = dict(getattr(lib, "extra", None) or {}, folder_types=kept)
    lib.save()
    return True


def moved(lib, old, new):
    """A folder was renamed or moved (new), or deleted (new None): what was set for it and the folders inside follows."""
    kept = _kept(lib)
    out, changed = {}, False
    for p, k in kept.items():
        if p == old or p.startswith(old + "/"):
            changed = True
            if new is not None:
                out[new + p[len(old):]] = k
        else:
            out[p] = k
    if new is not None and old not in kept and folder_type(lib, old) and not folder_type(lib, new):
        out[new] = folder_type(lib, old); changed = True     # a starter folder keeps its type under its new name
    if changed:
        lib.extra = dict(getattr(lib, "extra", None) or {}, folder_types=out)
    return changed


def given(lib, d):
    """A person already gave the document a type: a mark, or a role they chose."""
    return bool(any(d.get(k) for k in FLAGS) or lib.returns_of(d) or not (d.get("role_by") or {}).get("suggested", True))


def land(lib, d, auto=False, save=True):
    """A new document takes the type its folder gives, unless a person gave it one (auto: it came in by itself, so
    nobody did). Returns the type taken, or ""."""
    import docfolders as F
    if d is None or any(d.get(k) for k in FLAGS) or lib.returns_of(d) or (not auto and given(lib, d)):
        return ""
    key = gives(lib, F.place_of(lib, d))
    if not key or key in of(lib, d):
        return ""
    if key == "customer":
        d["role"] = "matrix"
    elif key == "reference":
        d["role"] = "reference"
    elif key in RETURNS:
        d["returns"] = [key]
    elif key == "draft":
        import draftvols as DVL
        if not DVL.can_mark(lib, d):
            return ""
        d["draft"] = True                                         # DF1: its volume comes from Draft of, never its folder
        __import__("versionlabel").draft_labels(d)                 # 4.203.0: its versions read Draft N
    else:
        d["own_type"] = name(key)
    if save:
        lib.save()
    return key
