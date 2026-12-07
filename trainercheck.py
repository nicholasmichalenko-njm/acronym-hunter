"""The slim trainer's Check step (TR2, 4.162.0): which corrected lines are worth a look before teaching. Claude's call on
the reader training direction (2026-12-07): a line two people corrected differently, a correction the reader already
reads right, and a line whose picture is too small or blank. Everything else is taught unless dropped. Rules only (No
AI); standard library and Pillow; nothing leaves the PC."""
import os

DIFFERENT = "Corrected two ways"
SAME = "Already read right"
SMALL = "Picture too small"
BLANK = "Picture blank"
NONE = "No picture"
REASONS = (DIFFERENT, SAME, SMALL, BLANK, NONE)
MIN_SIDE = 8                 # pixels: a line picture smaller than this on either side cannot teach a letter


def _picture_problem(path):
    """SMALL, BLANK, NONE or '' for the line picture at path."""
    if not os.path.isfile(path):
        return NONE
    try:
        from PIL import Image
        with Image.open(path) as im:
            if min(im.size) < MIN_SIDE:
                return SMALL
            lo, hi = im.convert("L").getextrema()
            return BLANK if hi - lo < 16 else ""
    except (OSError, ValueError):
        return SMALL


def worth_a_look(samples, train_dir):
    """[(sample, reason)] in the samples' order. samples: corrections.samples() rows ("rel", "text", "read")."""
    answers = {}
    for s in samples:
        if s.get("read"):
            answers.setdefault(s["read"], set()).add(s.get("text", ""))
    out = []
    for s in samples:
        why = ""
        if s.get("read") and len(answers.get(s["read"], ())) > 1:
            why = DIFFERENT
        elif s.get("read") and s["read"] == s.get("text"):
            why = SAME
        else:
            why = _picture_problem(os.path.join(train_dir, str(s.get("rel", "")).replace("/", os.sep)))
        if why:
            out.append((s, why))
    return out
