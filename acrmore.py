"""More of the acronym work on a session (3.51.0, brought back from the classic window): meaning from context, terms
added by hand, adding to the Acronym Database and its Exclusion List, the customer definitions' sources, equations.

All functions take the AcronymSession. Rules only (No AI); nothing leaves the PC."""
import os

import app_gui as A
import diag


# ------------------------------------------------------------------ meaning from context
def context_targets(s):
    """{term: (definitions, locations, long forms spelled out)} for every term with several meanings to choose from."""
    out = {}
    for term, d in s.results.items():
        st = A.status_text(d.get("status", ""))
        if d.get("excluded") or d.get("known") or d.get("gone") or not st.upper().startswith(("CHOOSE DEFINITION", "CUSTOMER DOCS DIFFER")):
            continue
        defs = d.get("customer_definitions") if st.upper().startswith("CUSTOMER DOCS DIFFER") else d.get("definitions", [])
        defs = [x for x in (defs or []) if x and not x.startswith("MULTIPLE")]
        if len(defs) >= 2:
            lfs = [u.get("lf", "") for u in (d.get("first_use") or {}).values() if u.get("lf")]
            out[term] = (defs, list(d.get("locations", [])), lfs)
    return out


def suggest_context(s, path_of):
    """Reads the words around every place each multi-meaning term is used and suggests the meaning that fits. Keeps
    each suggestion on the term (d["context"]); the person still decides. Returns how many terms got one."""
    import context as X
    targets = context_targets(s)
    texts, n = {}, 0
    for term, (defs, locs, lfs) in targets.items():
        places = {}
        for loc in locs:
            name = A._file_of(loc)
            if name not in texts:
                p = path_of(name)
                try:
                    texts[name] = A.typed_chunks(p) if p and os.path.isfile(p) else []
                except Exception:  # noqa: BLE001
                    diag.swallowed()
                    texts[name] = []
            want = loc.split(" [OCR fix", 1)[0]
            wins = [w for lbl, t in texts[name] if lbl == want for w in X.windows(t, term)]
            if wins:
                places[loc] = wins
        sug = X.suggest(defs, places, lfs)
        d = s.results[term]
        if sug:
            d["context"] = sug
            if sug.get("definition"):
                n += 1
    diag.activity("context_suggested", terms=n)
    s.save()
    return n


def accept_context(s, terms=None):
    """The context suggestion becomes the choice (like Apply Choice) for the terms given, or every term that has one."""
    terms = [t for t in (terms or list(s.results)) if ((s.results.get(t) or {}).get("context") or {}).get("definition")]
    for t in terms:
        d = s.results[t]
        choice = d["context"]["definition"]
        opt = next((o for o in d.get("definitions", []) if o == choice or o.endswith(choice)), choice)
        s.choose(t, opt)
    diag.activity("context_accepted", n=len(terms))
    return len(terms)


# ------------------------------------------------------------------ terms added by hand
def add_manual(s, term, category="Acronym", definition="", document="", to=("results",)):
    """A term the scan did not find. to: any of "results" (listed with the scan's terms), "list" (this effort's acronym
    list), "database" (the Acronym Database). Returns what was done, in words."""
    term, alt = written(term)
    if not term:
        return ""
    if alt and s.effort is not None:                    # 4.187.10: "GB (Gb)" typed: GB in the list, Gb its other writing
        said = add_manual(s, term, category, definition, document, tuple(set(to) | {"list"}))
        make_alt(s, alt, term)
        return f"{said}; {alt} is another way of writing it"
    said = []
    if "results" in to:
        item = {"category": category or "Acronym", "count": 0, "locations": [document] if document else [], "definitions": [definition] if definition else [],
                "selected_definition": definition or "", "status": "ADDED MANUALLY", "manual": True, "in_db": False, "excluded": False}
        have = s.results.get(term)
        if have is not None and not have.get("manual"):
            # 4.29.3 (Nicholas 2026-11-13): the scan already holds this term (a reading fixed to a term found elsewhere).
            # Its record stays: its places, its definition and whether it is in the effort's list. Only the place is added.
            # Before, the record was replaced, so a term already added went back to undecided.
            if document and document not in (have.get("locations") or []):
                have.setdefault("locations", []).append(document)
            if definition and definition not in (have.get("definitions") or []):
                have.setdefault("definitions", []).append(definition)
            said.append("already found by the scan: this place is added to it")
        else:
            if have is not None:                                # added by hand before: keep its place in the list
                for k in ("effort", "known", "list_definition"):
                    if have.get(k) is not None:
                        item[k] = have[k]
                item["locations"] = sorted(set(have.get("locations") or []) | set(item["locations"]))
            s.manual_items[term] = item
            s.results[term] = dict(item)
            said.append("listed with the scan's terms")
    if "list" in to and s.effort is not None:
        if term not in s.results:
            s.results[term] = {"category": category or "Acronym", "count": 0, "locations": [], "definitions": [definition] if definition else [],
                               "selected_definition": definition or "", "status": "ADDED MANUALLY", "manual": True}
        s.add([term], definition)
        # 4.187.10 (his words, 2026-12-14 15:36 MT: "When adding a term manually, it appears to not be added to the effort
        # list. I have to find it then say put back in list ... Both ways should work"): adding by hand is his word that
        # it is a term, so one called Not a term before goes back In the list (Add a term, and the page's Add as a term).
        import effort as E
        if (s.effort.rows.get(term) or {}).get("Status") != E.IN:
            s.list_status([term], E.IN)
        said.append("added to the acronym list")
    if "database" in to and definition:
        import acrdb
        acrdb.add_terms([(term, category, definition)])
        said.append("added to the Acronym Database")
    s.save()
    diag.activity("acronym_added_by_hand", n=1)
    return f"{term}: " + ", ".join(said) if said else ""


def remove_manual(s, term):
    if term not in s.manual_items:
        return False
    s.manual_items.pop(term, None)
    d = s.results.get(term)
    if d is not None and d.get("manual"):
        s.results.pop(term, None)
    s.save()
    return True


# ------------------------------------------------------------------ the Acronym Database
def add_to_database(s, terms):
    """The terms' chosen meanings into the Acronym Database (apart from the effort list). Returns the counts."""
    import acrdb
    items = []
    for t in terms:
        d = s.results.get(t) or {}
        defn = d.get("selected_definition") or ""
        row = (s.effort.rows.get(t) if s.effort is not None else None) or {}
        defn = row.get("Definition") or defn
        items.append((t, d.get("category") or "Acronym", defn))
    got = acrdb.add_terms(items)
    diag.activity("acronym_db_added", added=got["added"])
    return got


def add_list_to_database(s, terms=None):
    """3.51.0, usually after submission: terms from this effort's acronym list (approved ones by default) into this
    PC's database. Returns the counts."""
    import acrdb
    if s.effort is None:
        return {"added": 0, "updated": 0, "same": 0}
    rows = s.effort.rows
    pick = terms if terms is not None else [t for t, r in rows.items() if r.get("Status") != "Not a term" and (r.get("Definition") or "").strip()]
    items = [(t, _type(s, t, rows[t]), rows[t].get("Definition", "")) for t in pick if t in rows]   # 4.154.0 (DB1): its Type
    got = acrdb.add_terms(items)
    diag.activity("acronym_list_to_db", added=got["added"])
    return got


def _type(s, t, row):
    """The Type a term carries into the database: the list row's, else the find's, else Acronym; never a candidate."""
    cat = row.get("Type") or row.get("Category") or ((s.results or {}).get(t) or {}).get("category") or "Acronym"
    return str(cat).replace(" (Candidate)", "").strip() or "Acronym"


def to_exclusion_list(s, terms, reason=""):
    """Onto the Exclusion Lists' Terminology tab (never shown to decide in any effort); left out here at once."""
    import acrdb
    n = acrdb.exclusion_add([(t, (s.results.get(t) or {}).get("category", "Acronym"), reason) for t in terms])
    for t in terms:
        d = s.results.get(t)
        if d is not None:
            d["excluded"] = True
            d["status"] = "On the Exclusion List"
    s.save()
    diag.activity("acronym_exclusion_added", n=n)
    return n


# ------------------------------------------------------------------ what the card shows
def found_line(d):
    """(meaning, where it came from) for the ready line: the customer's definition first, then the database's, or None."""
    cust = [x for x in d.get("customer_definitions") or [] if x]
    if cust and d.get("selected_definition") != cust[0]:
        return cust[0], ", ".join(sources_of(d, cust[0])[:3]) or "the customer's documents"
    defs = [x for x in d.get("definitions") or [] if x and not x.startswith(("MULTIPLE", "["))]
    if len(defs) == 1 and defs[0] != d.get("selected_definition"):
        return defs[0], "the Acronym Database"
    return None


def sources_of(d, definition):
    """The customer documents a definition was found in (file names)."""
    return list(dict.fromkeys(A._file_of(h.get("where", "")) for h in d.get("custdef_all") or []
                              if h.get("definition") == definition and h.get("where")))


def equation_symbols(s, term):
    """For a term found in an equation: [(symbol, its meaning or '')] of the equation's other symbols, or []."""
    d = s.results.get(term) or {}
    eq_locs = [l for l in d.get("locations", []) if "[equation" in l]
    if not eq_locs:
        return []
    out = []
    for t, x in s.results.items():
        if t == term or not any(l in x.get("locations", []) for l in eq_locs):
            continue
        if "symbol" in str(x.get("category", "")).lower() or "equation" in str(x.get("category", "")).lower():
            out.append((t, "" if (x.get("selected_definition") or "").startswith("[") else x.get("selected_definition", "")))
    return sorted(out, key=lambda r: (bool(r[1]), r[0]))


# ------------------------------------------------------------------ alternate forms (C2 and C&C), kept in the acronym list
def _squash(t):
    import re
    return re.sub(r"[^A-Z0-9]", "", (t or "").upper())


def alt_candidates(s, alt):
    """Likely terms an alternate form belongs to: the same letters without &, /, - or case first."""
    pool = list(s.effort.order) if s.effort is not None else []
    pool += [t for t in s.results if t not in pool and not s.results[t].get("file_error") and not t.startswith("[")]
    pool = [t for t in pool if t != alt]
    sq = _squash(alt)
    close = [t for t in pool if _squash(t) == sq or (len(_squash(t)) >= 2 and (_squash(t).startswith(sq) or sq.startswith(_squash(t))))]
    return close + [t for t in pool if t not in close]


def written(text):
    """4.187.10 (his words, 2026-12-14 15:51 MT: "When I try to add a different way of showing a certain acronym in
    parentheses. for example, GB (Gb), it adds it as a new item in the list"): a term typed as "GB (Gb)" is GB, also
    written Gb (the lists' own way of showing another writing). Returns (term, other writing); the other writing is ""
    unless the part in brackets is the same letters and numbers as the term, capitals aside."""
    import re
    t = " ".join(str(text or "").split())
    m = re.match(r"^(.+?)\s*\(\s*([^()]+?)\s*\)$", t)
    if not m:
        return t, ""
    key = lambda x: re.sub(r"[^0-9a-z]", "", x.casefold())
    term, alt = m.group(1).strip(), m.group(2).strip()
    return (term, alt) if key(term) and key(term) == key(alt) and term != alt else (t, "")


def make_alt(s, alt, primary):
    """alt is another way of writing primary: kept in the primary's Alt forms in the acronym list; alt keeps its own
    row in the results, labelled with the primary and its meaning. Returns True when done."""
    if s.effort is None or not primary or primary == alt:
        return False
    if primary not in s.effort.rows:
        if primary not in s.results:                    # 4.187.10: a term never found (GB typed for Gb) is added by hand
            add_manual(s, primary, to=("results", "list"))
        else:
            s.add([primary])
    if primary not in s.effort.rows:
        return False
    s.effort.add_alt(primary, alt)
    s._save_effort_list()
    s.apply_effort()
    s.save()
    diag.activity("acronym_alt_made")
    return True


def unmake_alt(s, alt):
    """alt is a term of its own again."""
    if s.effort is None:
        return False
    primary = s.effort.alt_map().get(alt)
    if not primary:
        return False
    s.effort.set_alts(primary, [a for a in s.effort.alts(primary) if a != alt])
    s._save_effort_list()
    d = s.results.get(alt)
    if d is not None:
        d.pop("alt_of", None)
    s.apply_effort()
    s.save()
    return True
