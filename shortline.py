"""A paragraph that ends on a line of one or two words (RC5 of claude/stationkeeper-rules-direction.md, his card of
2026-12-20 20:08 MT, "Today's three, plus four"): in a page-limited effort each short last line costs a full line of
the page budget, so Copy Review flags it (a Check, never a fix). Copy Review reads the text, not Word's laid-out page,
so the lines are an estimate from the body text's size and the text width: Word decides the real lines. Rules only;
nothing leaves the PC."""

AVG_EM = 0.5                 # an average character's width, in ems, for the usual body fonts
LONGEST = 2                  # a last line of this many words or fewer is flagged


def line_chars(size_pt=11, width_in=6.5):
    """About how many characters a line of body text holds."""
    try:
        size, width = float(size_pt or 11), float(width_in or 6.5)
    except (TypeError, ValueError):
        size, width = 11.0, 6.5
    return max(20, int(width * 72 / (size * AVG_EM)))


def last_line(text, chars):
    """The words on the last line when text is wrapped at chars per line, or [] when it fits on one line."""
    words = (text or "").split()
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    if cur:
        lines.append(cur)
    return cur.split() if len(lines) > 1 else []


def short(text, chars):
    """The short last line's words when the paragraph ends on one or two words; [] otherwise."""
    got = last_line(text, chars)
    return got if 0 < len(got) <= LONGEST else []


def for_effort(config_dir, ws):
    """line_chars for the effort's body text: its size and the paper's width less the side margins."""
    try:
        import effortformat as EFM
        import prodrules as PRL
        size = EFM.get(config_dir, ws, "body_size")["shown"]
        paper = PRL.PAGE_SIZES.get(EFM.get(config_dir, ws, "paper")["shown"] or "Letter", (8.5, 11))[0]
        left = float(EFM.get(config_dir, ws, "margin_left")["shown"] or 1)
        right = float(EFM.get(config_dir, ws, "margin_right")["shown"] or 1)
        return line_chars(size, paper - left - right)
    except Exception:  # noqa: BLE001
        __import__("diag").swallowed()
        return line_chars()
