"""4.203.0: the label a document's new version gets when none is given (Nicholas 2026-12-16 9:28 MT: "Also adding a
new draft of a doc automatically calls them Ammendments. They are not Ammendments. They are drafts").
  next_label(d, draft)  one of our drafts: Draft 1, Draft 2 ...; the customer's document: Original, Amendment 1 ...
                        (only the customer's documents have amendments); any other document: Original, Version 2 ...
  draft_labels(d)       a draft's versions labelled the customer's way (Original, Amendment N, as before 4.203.0)
                        read Draft 1, Draft 2 ... by their place; a label someone typed, or the release a version
                        arrived as, is kept. Returns how many changed.
Rules only (No AI)."""


def next_label(d, draft=None):
    n = len(d.get("versions") or [])
    if d.get("draft") if draft is None else draft:
        return f"Draft {n + 1}"
    if d.get("category", "customer") == "customer":
        return f"Amendment {n}" if n else "Original"
    return f"Version {n + 1}" if n else "Original"


def draft_labels(d):
    n = 0
    for i, v in enumerate(d.get("versions") or []):
        given = "Original" if i == 0 else f"Amendment {i}"
        if v.get("label") == given and not v.get("arrived_as"):
            v["label"] = f"Draft {i + 1}"
            n += 1
    return n
