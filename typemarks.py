"""A document's type, the mark that says which tool reads it (4.172.0, step DH3 of the Documents hub; Nicholas
2026-12-10: "documents should be able to be categorized by type", "how each document is assigned is what affects what
tools use it and how"; his card answer D5: "Eight fixed types").

The eight: Customer document, Draft, To redline, Form to fill in, File to submit, Effort outline, Effort template,
Reference. Each feeds one tool; Reference feeds none. A document may carry two (a customer's SOW that is also To
redline). The saved words do not change: a type is read from what a document already keeps (role matrix; draft;
returns redline, fill, submit; role context or reference), so an effort made before reads the same. Effort outline and
Effort template are two new keys a document may carry ("outline", "template").

A folder may give a type: a file that lands in it takes that type unless a person already gave it one. The customer's
folder and a new effort's Drafts, To redline, Forms and files to submit and Reference have theirs; any other folder has
none until one is set (kept with the documents as "folder_types": {place: type}; "" says none). Moving a file later
never changes its type.

of(lib, d) -> the document's types, in the order above        names(lib, d) -> the words
used_by(keys) -> [(tool, page)]                                 matches(lib, d, key)
folder_type(lib, place) / gives(lib, place) / set_folder_type(lib, place, key) / moved(lib, old, new)
land(lib, d) -> the type a new document took from its folder, or ""
Rules only; nothing leaves the PC."""

TYPES = (("customer", "Customer document"), ("draft", "Draft"), ("redline", "To redline"), ("fill", "Form to fill in"),
         ("submit", "File to submit"), ("outline", "Effort outline"), ("template", "Effort template"), ("reference", "Reference"))
NAMES = dict(TYPES)
ORDER = [k for k, _n in TYPES]
# the tool each type feeds: (what a person reads, the page it opens)
USED_BY = {"customer": (("Shred", "assign"),), "draft": (("Acronyms", "acronyms"), ("Drafts", "drafts")),
           "redline": (("Redlining", "redline"),), "fill": (("Deliverables", "deliverables"),),
           "submit": (("Deliverables", "deliverables"),), "outline": (("Outline", "outline"),),
           "template": (("Setup", "setups"),), "reference": ()}
TONES = {"customer": "cust", "draft": "ctx", "redline": "crit", "fill": "warn", "submit": "warn", "outline": "req",
         "template": "req", "reference": "head"}
RETURNS = ("redline", "fill", "submit")
FLAGS = ("draft", "outline", "template")
STARTER = {"Drafts": "draft", "To redline": "redline", "Forms and files to submit": "submit", "Reference": "reference"}


def of(lib, d):
    """The document's types. Reference shows only when it has no other."""
    role = lib.role_of(d)
    got = set()
    if role == "matrix":
        got.add("customer")
    got.update(k for k in FLAGS if d.get(k))
    got.update(k for k in lib.returns_of(d) if k in RETURNS)
    if not got and role in ("context", "reference"):
        got.add("reference")
    return [k for k in ORDER if k in got]


def names(lib, d):
    return [NAMES[k] for k in of(lib, d)]


def matches(lib, d, key):
    return key in of(lib, d)


def used_by(keys):
    """[(tool, page)] for a document's types, each tool once."""
    out = []
    for k in keys:
        for pair in USED_BY.get(k, ()):
            if pair not in out:
                out.append(pair)
    return out


def set_flag(lib, doc_id, key, on):
    """Effort outline or Effort template, on or off. Returns True when it changed."""
    d = lib.doc(doc_id)
    if d is None or key not in ("outline", "template") or bool(d.get(key)) == bool(on):
        return False
    if on:
        d[key] = True
    else:
        d.pop(key, None)
    lib.save()
    return True


# ---------------------------------------------------------------------------------------------- a folder's type
def _kept(lib):
    return dict((getattr(lib, "extra", None) or {}).get("folder_types") or {})


def folder_type(lib, place):
    """The type this folder gives by itself: what was set for it, else the customer's folder's and a starter folder's own."""
    kept = _kept(lib)
    if place in kept:
        return kept[place] if kept[place] in NAMES else ""
    if place and place in _customer(lib):
        return "customer"
    return STARTER.get(place, "") if place and "/" not in place else ""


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
    """key: one of the eight, or "" for none. Kept with the documents."""
    if not place or key not in NAMES and key != "":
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


def volume_of_place(lib, place):
    """The volume a folder names: a folder inside one that gives Draft (Drafts/Volume 1 Technical), by its own name."""
    if not place or place.startswith("*") or "/" not in place:
        return ""
    return place.split("/")[-1] if gives(lib, "/".join(place.split("/")[:-1])) == "draft" and gives(lib, place) == "draft" else ""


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
        d["draft"] = True
        vol = volume_of_place(lib, F.place_of(lib, d))            # 4.174.0 (DH5): the folder under Drafts answers it
        if vol and not d.get("volume"):
            d["volume"] = vol
    else:
        d[key] = True
    if save:
        lib.save()
    return key
