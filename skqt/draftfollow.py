"""A page's Draft chooser goes on to the next draft when it comes in (4.313.0; UF-2, G13). The rule is newestdraft's; this
keeps what the page last saw, for the effort that is open."""
import diag
import newestdraft as ND


def follow(page, path):
    ws = getattr(page.host, "ws", None)
    if getattr(page, "_new_for", None) is not ws:
        page._new_for, page._new_seen = ws, {}
    try:
        return ND.follow(ws, path, page._new_seen)
    except Exception:  # noqa: BLE001  Documents could not be read: the page keeps the draft it has
        diag.swallowed()
        return path
