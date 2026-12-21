"""Variants of a decided term follow it (4.233.0, VT1; his card 2026-12-18 19:55 MT: "Yes, tie them automatically"; his
words that evening: "If I say that this found item is this definition, I don't want to have to reconfirm that each time it
comes up throughout the document. Right now, I'm seeing that sometimes I'm confirming the same thing over and over").

A decision holds for one writing. Once a term is on the effort's list (In the list), a find still to decide that is only
another writing of it is tied to it, with its meaning, and never asked: its plural (SDSs, SDSes, SDS's, and with the full
stop that ends a sentence), the term with a final period (SDS.) or a period after each letter (S.D.S.), or the same letters in other capitals (Sds; never PoP for POP, nor an English word such as Its for ITS).
Word text already folds a plural into its term when it reads; these writings come mostly from pictures and odd typing. A plural is
tied as Plural of, the others as Form of (acrsession's plurals and forms), so Lists shows them under the term and they are
never rows of their own. Untie (clear_plural, clear_form) is remembered: that writing is not tied again by itself. A tie
made here goes when its term leaves the list. Rules only (No AI); nothing leaves the PC; no Qt."""
import acrpages as AG


def _decided(results):
    return {t for t, d in results.items() if d.get("effort") == "In the list" and not d.get("alt_of")
            and not d.get("plural_of") and not d.get("form_of")}


def base_of(term, decided, folded=None):
    """(base, "plural" or "form") when term is only another writing of a decided term; None."""
    t = str(term or "")
    if not t or t in decided:
        return None
    import acrsession
    sing = acrsession.AcronymSession.singular_guess(t)
    if sing and sing in decided:
        return sing, "plural"
    if t.endswith(".") and t[:-1] in decided:
        return t[:-1], "form"
    if "." in t and t.replace(".", "") in decided and len(t.replace(".", "")) >= 2:    # S.D.S. for SDS
        return t.replace(".", ""), "form"
    folded = folded if folded is not None else _folded(decided)
    hit = folded.get(t.casefold())
    if hit and len(hit) == 1 and _plain_caps(t, hit[0]):
        return hit[0], "form"
    return None


def _plain_caps(t, base):
    """Other capitals tie only a plain writing of an all-capitals term (Sds or SDS for SDS), never a deliberate mixed
    form (PoP is not POP: the Wall of Truth's right forms) nor an English word (Its is not ITS)."""
    letters = [c for c in t if c.isalpha()]
    if not letters or not all(c.isupper() for c in base if c.isalpha()):
        return False
    title = letters[0].isupper() and all(c.islower() for c in letters[1:])
    if not (title or all(c.isupper() for c in letters)):
        return False
    try:
        import app_gui
        return t.lower() not in app_gui.common_words()
    except Exception:  # noqa: BLE001  no word list: tie only all capitals
        return all(c.isupper() for c in letters)


def _folded(decided):
    out = {}
    for b in decided:
        out.setdefault(b.casefold(), []).append(b)
    return out


def apply(s):
    """Ties every find to decide that is another writing of a decided term; drops a tie made here whose term left the
    list. Returns the terms newly tied."""
    if not hasattr(s, "plurals") or not getattr(s, "results", None):
        return []
    auto = s.__dict__.setdefault("variants_auto", {})
    no = s.__dict__.setdefault("variant_no", [])
    pl, fm = dict(getattr(s, "plurals", {}) or {}), dict(getattr(s, "forms", {}) or {})
    decided = _decided(s.results)
    changed = False
    for t, base in list(auto.items()):                     # its term left the list: the tie made here goes
        if base not in decided:
            auto.pop(t, None)
            for store in (pl, fm):
                if store.get(t) == base:
                    store.pop(t, None)
            d = s.results.get(t)
            if d is not None:
                for k in ("plural_of", "form_of", "alt_of"):
                    d.pop(k, None)
                d["status"] = "Needs Review"
            changed = True
    folded, new = _folded(decided), []
    for t, d in s.results.items():
        if t in no or t in pl or t in fm or AG.state_of(d) != "decide" or d.get("effort") or d.get("wrong_of"):   # 4.248.0: never a wrong form
            continue
        got = base_of(t, decided, folded)
        if got is None:
            continue
        base, kind = got
        (pl if kind == "plural" else fm)[t] = base
        auto[t] = base
        new.append(t)
    if new or changed:
        s.plurals, s.forms = pl, fm
        s.apply_plurals()
        s.apply_forms()
    for t, base in auto.items():                           # the decided term's meaning, over a placeholder the read gave
        d, bd = s.results.get(t), s.results.get(base) or {}
        if d is not None and bd.get("selected_definition"):
            d["selected_definition"] = bd["selected_definition"]
    return new


def untied(s, term):
    """Untie (Not a plural, Not a form), whoever tied it: that writing is not tied again by itself."""
    s.__dict__.setdefault("variants_auto", {}).pop(term, None)
    no = s.__dict__.setdefault("variant_no", [])
    if term not in no:
        no.append(term)
