"""The lines of "Complete means" that Copy Review checks, and the rules on each (4.298.0, BD-A;
claude/stationkeeper-where-things-stand-direction.md, "What complete means, job by job"). Every rule is on one line. The
cross-references belong to Formatting, so nobody checks them twice.

counts(found, status, level, before) -> {job: {line: {"left", "accepted", "skipped"}}}: only the lines this level reads in
full. No Qt; nothing leaves the PC."""
import techedit as T

CHECKED = (
    ("techedit", "spelling", "No misspellings or typing slips, in text or figures",
     ("doubled", "spaces", "space_punct", "unmatched", "blank_paras", "spelling", "fig_spelling")),
    ("techedit", "one_way", "Terms, capitals, hyphens and acronyms one way",
     ("variants", "hyphen_forms", "government", "capitals", "names", "customer_terms", "acr_case", "acr_twice", "prefix_closed",
      "ly_hyphen", "compound_mod")),
    ("techedit", "numbers", "Numbers, units, dashes and punctuation follow Rules",
     ("range_dash", "unit_space", "numbers_small", "numbers_large", "serial_comma", "percent", "keep_together", "num_start",
      "num_category", "range_from", "dash_break", "colon_cap", "eg_comma", "quote_punct", "quotes", "feet_inches", "us_form", "unit_symbol",
      "unit_numeral", "unit_mixed", "data_rate", "unit_power")),
    ("techedit", "headings", "Headings and lists follow Rules",
     ("list_punct", "list_caps", "list_lead", "list_parallel", "heading_case")),
    ("techedit", "behind", "Nothing left behind", ("placeholders", "stale", "file_left", "field_outside", "field_date", "field_name")),
    ("techedit", "plain", "Long sentences, passive voice and weak promises dealt with",
     ("long_sentence", "short_last", "passive", "voice_person", "voice_tense", "voice_weak", "wordy", "nominal", "shall",
      "claims", "captions", "banned")),
    ("formatting", "xrefs", "Cross-references work and show the current number",
     ("xref_broken", "xref_error", "xref_stale", "xref_mismatch", "xref_typed", "xref_range_ends",
      "xref_range", "xref_range_word", "field_style", "field_missing", "field_error")))


def counts(found, status, level, before=None):
    """found: this draft's findings; status {key: "Accepted" | "Skipped"}; before {rule: how many are left out of found
    because they were skipped before}."""
    before, out = before or {}, {}
    for job, line, _words, rules in CHECKED:
        if not all(T.rule_on(r, level) for r in rules):
            continue
        st = [status.get(f["key"], "") for f in found if f["rule"] in rules]
        out.setdefault(job, {})[line] = {"left": sum(1 for s in st if not s), "accepted": st.count("Accepted"),
                                         "skipped": st.count("Skipped") + sum(before.get(r, 0) for r in rules)}
    return out
