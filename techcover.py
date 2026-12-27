"""What Copy Review leaves to the cover (4.356.0, E15): the pages before the contents list and the legend that marks the
data. Their words are prescribed or set out as lines, so the checks on how a sentence is written leave them out; spelling
and mechanics still read them. Rules only (No AI); standard library only."""
import re

_CONTENTS = re.compile(r"^(?:table of )?contents$", re.I)
_LEGEND = re.compile(r"\bdata that shall not be disclosed outside the government\b|\bsubject to the restriction on the title page\b|"
                     r"\brestriction does not limit the government.s right\b", re.I)
WORDING = ("Plain language", "Chicago style", "Customer language", "Persuasion", "Voice", "Numbers", "Punctuation", "Banned phrases")


def places(paras):
    """The numbers of the paragraphs that are cover or legend. With no contents list the first page is text; the list's own title goes with the cover."""
    at = -1
    for k, p in enumerate(paras):
        style = (p.get("style") or "").lower().replace(" ", "")
        if _CONTENTS.match(p["text"].strip()) or style.startswith("tocheading"):
            at = k
            break
        if style.startswith("heading"):                    # the text has begun: a later "Contents" is no contents list
            break
    return {p["i"] for k, p in enumerate(paras) if k <= at or _LEGEND.search(p["text"])}


def without(out, paras):
    skip = places(paras)
    return [f for f in out if not (f["para"] in skip and f["group"] in WORDING)] if skip else out


def lines(t, gaps, spans):
    """Sentences cut again at the paragraph's own line breaks and tabs: a title page is set out in lines."""
    out = []
    for a, b in spans:
        cuts = [a] + sorted(g for g in set(gaps or ()) if a < g < b) + [b]
        out += [(x, y) for x, y in zip(cuts, cuts[1:]) if t[x:y].strip()]
    return out
