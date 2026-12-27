"""What a customer's sentence says about handing the proposal in, not about what it says (4.312.0; UF-1, G6 of
claude/stationkeeper-user-flows.md: the due date, the portal, the file size and the file names were suggested as Response
Instructions and became sections of the outline).

kind(sentence) -> "date" (it sets when proposals or questions are due), "sub" (how: the portal, the copies, the file
kind, size and names) or "". A sentence that also asks for something to be written is "": it stays an instruction.
rules(sentence) -> the submission rules it sets, as subreq reads them. words(sentence) -> "file size: 25 MB".
Rules only (No AI); standard library only; nothing leaves the PC."""
import re

import subreq as SR

_KINDS = ("File", "Delivery", "Copies", "Contact")
# what a sentence hands in: the proposal itself, not a plan or a list it asks for
_WHOLE = (r"(?:proposals?|offers?|quotes?|quotations?|responses?|submissions?|submittals?|packages?|volumes?(?:\s+(?:[ivx]+|\d))?|files?|"
          r"(?:electronic\s+|hard\s+|paper\s+|printed\s+)?cop(?:y|ies)|questions?|clarifications?|slides?|PDFs?)")
_ASKS = re.compile(r"\b(?:describe|discuss|address|explain|demonstrate|identify|propose|present|summarize|detail|include|contain|show|define|outline|"
                   r"complete|consist|list|sign)\b", re.I)
_HANDS = re.compile(r"\b(?:submit|provide|deliver|furnish|upload|send|prepare|develop|return)\s+(?!by\b|via\b|through\b|in\b|to\b|as\b|electronically\b)(?P<what>[^.;,]{2,120})", re.I)
_IS_WHOLE = re.compile(rf"^(?:(?:the|their|its|all|any|each|every|an?|one|two|three|four|five|six|\d+|\(\d+\)|complete[d]?|signed|entire|final|original|"
                       rf"technical|price|cost|management|electronic|searchable|and|separate|written)\s+)*{_WHOLE}\b"
                       r"(?!\s+(?:team|schedule|plan|matrix|manager|references?))", re.I)
_PASSIVE = re.compile(rf"\b{_WHOLE}\b[^.;]{{0,40}}?\b(?:shall|must|will|should|may|are\s+to|is\s+to)\s+(?:\w+ly\s+)?(?:be\s+)?(?:\w+ly\s+)?"
                      r"(?:submitted|delivered|uploaded|sent|provided|e-?mailed)\s+(?:\w+\s+){0,2}?(?:as|in|via|through|by|to|using|on)\b", re.I)
_FILES = re.compile(r"\bfiles?\b[^.;]{0,60}\b(?:password|encrypt\w*|macros?|virus\w*|compressed|zipped?|zip)\b", re.I)
_WORK = re.compile(r"\bthe\s+(?:contractor|government|agency|customer|contracting\s+officer)\s+(?:shall|must|will|may|intends?)\b", re.I)


def _asks_for_words(s):
    """Something is to be written or handed in that is not the proposal itself: a plan, a list, a redlined attachment."""
    if _ASKS.search(s):
        return not _FILES.search(s)
    return any(not _IS_WHOLE.match(m.group("what").strip()) for m in _HANDS.finditer(s))


def rules(sentence):
    return [r for r in SR.find(sentence) if r[0] in _KINDS]


def kind(sentence):
    s = " ".join((sentence or "").split())
    if not s or s.endswith("?") or _WORK.search(s) or _asks_for_words(s):
        return ""
    found = {r[0] for r in SR.find(s)}
    if found & {"Due", "Questions due"}:
        return "date"
    if _FILES.search(s) or _PASSIVE.search(s) or found & {"File", "Delivery", "Copies"}:
        return "sub"
    return ""


def words(sentence):
    """What the sentence sets, in the words of the Submission Checklist."""
    due = next((r for r in SR.find(sentence) if r[0] in ("Due", "Questions due")), None)
    if due is not None and kind(sentence) == "date":
        return f"{'questions' if due[0] == 'Questions due' else 'proposals'} due {due[2]}"
    return "; ".join(f"{s[0].lower()}{s[1:]}: {v}" if s != "Delivery" else f"sent by {v}" for _k, s, v in rules(sentence)) or "how the files are handed in"


def which_date(sentence):
    """"questions" or "proposal": whose due date the sentence sets."""
    return "questions" if any(r[0] == "Questions due" for r in SR.find(sentence)) else "proposal"


def to_file(sentence, rows=(), sid=""):
    """The rules to file from a sentence. One with no value the app reads keeps the customer's words. A subject another
    piece already filed with another value (PDF for the volumes, Excel for Volume IV) gets its own row."""
    s = " ".join((sentence or "").split())
    got = rules(s)
    if not got:
        got = [("File", "File protection" if _FILES.search(s) else "How the files are sent", s[:200])]
    have = {(r["kind"], r["subject"]): r for r in rows if r.get("manual")}
    out = []
    for kind_, subject, value in got:
        name, n, vol = subject, 2, SR.VOLUME.search(s)
        while (kind_, name) in have and have[(kind_, name)].get("value") != value and _sid(have[(kind_, name)]) != sid:
            if vol and name == subject:
                name = f"{subject} ({' '.join(vol.group(0).split()[:2])})"
            else:
                name, n = f"{subject} ({n})", n + 1
        out.append((kind_, name, value))
    return out


def _sid(row):
    return row.get("sid") or (row.get("source") or {}).get("sid", "")


# 4.356.0 (D62 5): a customer heading whose whole title is about handing the proposal in is no section of ours
_HEAD = re.compile(r"^(?:general (?:instructions?|submission instructions?)|"
                   r"(?:proposal|offer|quote|quotation|response) (?:submission|submittal|delivery|format(?:ting)?)(?: (?:instructions?|requirements?))?|"
                   r"(?:electronic )?submission(?: (?:instructions?|requirements?|of proposals|of offers|method|format))?|"
                   r"page (?:format(?:ting)?|limits?|limitations?|size|count)(?: (?:instructions?|requirements?))?|"
                   r"format(?:ting)?(?: (?:instructions?|requirements?))?|questions?(?: and answers)?|submission of questions)$", re.I)


def heading(title):
    """The heading only says how to hand the proposal in."""
    return bool(_HEAD.match(" ".join((title or "").split()).strip(" .:;-")))


def left_out(outline):
    """An outline the app made from the customer's headings, without those that only say how to submit. One with a
    section of ours under it stays; nothing left, the outline is as it was."""
    keep = []
    for i, o in enumerate(outline):
        num = o.get("num", "")
        below = [x for x in outline[i + 1:] if num and x.get("num", "").startswith(num + ".")]
        if not heading(o.get("title", "")) or any(not heading(x.get("title", "")) for x in below):
            keep.append(o)
    return keep or outline
