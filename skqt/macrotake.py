"""4.269.0 (MC1, open item 214): what the Stationkeeper Macros captured for the open effort comes in when a page opens
and when the window comes back to the front (Nicholas 2026-12-20 17:46 MT: "Does the app update right away too?"),
with a note: "2 added from Macro: ...". The Formatting page waits while it has changes not saved (its save would write
over them); they come in once it is saved. See macrocapture.py."""
import diag


def run(win):
    """Take in the effort's captures. Returns [(kind, name)] added."""
    if getattr(win, "ws", None) is None or not getattr(win, "effort_path", ""):
        return []
    pg = getattr(win, "prodstd_page", None)
    if pg is not None and getattr(pg, "dirty", False):
        return []
    try:
        import effortdata as ED
        import macrocapture as MC
        added = MC.take_in(win.config_dir, ED.folder(win.effort_path), win.ws)
    except Exception:  # noqa: BLE001  a capture never stops the window
        diag.swallowed()
        return []
    if added:
        win.toast(MC.says(added))
        if pg is not None and win.stack.currentWidget() is pg:
            pg.refresh()
        st = getattr(win, "styles_page", None)               # 4.354.1: a captured style shows there at once too
        if st is not None and win.stack.currentWidget() is st and any(k == "styles" for k, _n in added):
            st.refresh()
    return added
