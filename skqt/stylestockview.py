"""Styles, taking stock, on the Styles page (4.97.0; step FS1 of claude/stationkeeper-formatting-styles-first-direction.md).

What this adds to the page (stylespage): a Kept in column on every row (Styles tab and app, Both and they differ, App
only), with the row's status on the tab (Approved, Draft, Retired) and, on hover, each value the two do not agree on;
a count line under the bar; a Kept in filter beside Find; the tab's rows the app does not have, listed greyed with
their values (they cannot be selected: nothing is done with them here); and Rename..., a visible button (UX decisions
72 and 84) and the same on the row's menu. Nothing is merged, moved or written to the workbook (that is step FS4).
Rules only (No AI); nothing leaves the PC."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGraphicsOpacityEffect, QHBoxLayout, QInputDialog, QListWidgetItem, QVBoxLayout, QWidget

import diag
import stylelib as SL
import stylestock as SK
from . import design as D

KEPT_W = 130
TAB_ROLE = Qt.UserRole + 1                  # a greyed row's name on the Styles tab (its UserRole holds no style)


def add_filter(page, row):
    """Kept anywhere, On the Styles tab, In the app only, In both and different: beside Find."""
    page.where_f = QComboBox()
    for k, t in SK.WHERE:
        page.where_f.addItem(t, k)
    page.where_f.setToolTip("Where a style is kept: on the Styles tab of the Global Standards workbook, in the app, or both")
    page.where_f.currentIndexChanged.connect(lambda _i: page.fill_rows())
    row.addWidget(page.where_f)
    return page.where_f


def read_tab(page):
    """The Styles tab as the app last read it (read again each time the page opens)."""
    try:
        page.tab_rows = SK.tab(page.host.config_dir)
    except Exception:  # noqa: BLE001  the list still shows when the standard cannot be read
        diag.swallowed()
        page.tab_rows = {}
    return page.tab_rows


def tab_rows(page):
    return page.tab_rows if getattr(page, "tab_rows", None) is not None else read_tab(page)


def keep_where(page, rows):
    """The rows kept where the filter says. Also fills page.kept {style id: where_of} for the rows' cells."""
    want = page.where_f.currentData() or ""
    tab, out = tab_rows(page), []
    page.kept = {}
    for r in rows:
        it = page.lib.get(r["shown"])
        k = SK.where_of(page.lib, it, tab)
        page.kept[it["id"]] = k
        if SK.keep(k["where"], want):
            out.append(r)
    return out


def cell(k, renamed=""):
    """The Kept in cell of a row: where, then its status on the tab; what differs on hover."""
    w = QWidget(); w.setFixedWidth(KEPT_W)
    v = QVBoxLayout(w); v.setContentsMargins(8, 0, 8, 0); v.setSpacing(2)
    top = D.label(SK.WORDS[k["where"]], None if k["where"] == SK.DIFFER else "muted"); top.setObjectName("keptIn")
    v.addWidget(top)
    if k.get("status"):
        st = D.label(k["status"], "faint", wrap=False); st.setObjectName("keptStatus"); v.addWidget(st)
    if renamed:
        v.addWidget(D.label(f"On the tab as {renamed}", "faint"))
    v.addStretch(1)
    if k.get("diff"):
        w.setToolTip("The Styles tab's row and the app do not agree on:\n" + "\n".join(
            f"{what}: the row says {a}, the app has {b}" for what, a, b in k["diff"][:14])
            + (f"\nand {len(k['diff']) - 14} more" if len(k["diff"]) > 14 else ""))
    elif k["where"] == SK.APP:
        w.setToolTip("Kept in the app's library on this PC. The Styles tab of the Global Standards workbook has no row of this name.")
    elif k["where"] == SK.TAB:
        w.setToolTip("A row on the Styles tab of the Global Standards workbook. The app's library has no style of this name.")
    return w


def cell_for(page, it):
    k = getattr(page, "kept", {}).get(it["id"]) or SK.where_of(page.lib, it, tab_rows(page))
    row = k.get("row")
    renamed = row["name"] if row is not None and row["name"].casefold() != page.lib.base_of(it).casefold() else ""
    return cell(k, renamed)


def tab_only_widget(page, r):
    """A row of the Styles tab the app does not have: greyed, with its values, drawn as the style rows are."""
    from .stylespage import BOX, NAME_W, PreviewBox, SIZE_W, size_words
    v = r["values"]
    w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(8, 6, 8, 6); h.setSpacing(0)
    c0 = QWidget(); c0.setFixedWidth(NAME_W); cv = QVBoxLayout(c0); cv.setContentsMargins(0, 0, 8, 0); cv.setSpacing(3)
    nm = D.label(f"<b>{r['name']}</b>", None, wrap=False); nm.setTextFormat(Qt.RichText); cv.addWidget(nm)
    cv.addWidget(D.label(("Character" if SL.kind_of(v) == "character" else "Paragraph") + " style", "faint", wrap=False))
    cv.addWidget(D.label("from the Styles tab" + (f" · {r['set']}" if r.get("set") else ""), "muted"))
    cv.addStretch(1)
    h.addWidget(c0)
    box = PreviewBox(v, name=r["name"])
    bw = QWidget(); bw.setFixedWidth(BOX[0] + 12); bl = QVBoxLayout(bw); bl.setContentsMargins(0, 0, 12, 0); bl.addWidget(box); bl.addStretch(1)
    h.addWidget(bw)
    sz = D.label(size_words(v), "muted", wrap=False); sz.setFixedWidth(SIZE_W); sz.setAlignment(Qt.AlignTop | Qt.AlignLeft); h.addWidget(sz)
    h.addWidget(cell({"where": SK.TAB, "status": r["status"], "diff": []}))
    d = SL.describe(v)
    for key in ("font", "paragraph", "characters", "other"):
        lab = D.label(d[key], "muted"); lab.setContentsMargins(0, 0, 10, 0); lab.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lab.setMinimumWidth(60); h.addWidget(lab, 1)
    fx = QGraphicsOpacityEffect(w); fx.setOpacity(0.55); w.setGraphicsEffect(fx)
    w.setObjectName("tabOnlyRow")
    return w


def add_tab_only(page):
    """The tab's rows the app does not have, after the style rows (Every style only). Returns their names."""
    page.tab_only_names = []
    want = page.where_f.currentData() or ""
    if page.sid or want not in ("", SK.TAB):
        return []
    q = (page.find.text() or "").strip().casefold()
    kind = page.kind_f.currentData() if getattr(page, "kind_f", None) is not None else ""
    for r in SK.tab_only(page.lib, tab_rows(page)):
        if (q and q not in r["name"].casefold()) or (kind and SL.kind_of(r["values"]) != kind):
            continue
        w = tab_only_widget(page, r)
        li = QListWidgetItem(); li.setData(TAB_ROLE, r["name"]); li.setFlags(Qt.ItemIsEnabled); li.setSizeHint(w.sizeHint())
        page.rows.addItem(li); page.rows.setItemWidget(li, w)
        page.tab_only_names.append(r["name"])
    return page.tab_only_names


def fill_line(page):
    """The count line under the bar, for the whole library whatever the list is filtered to."""
    import styleown as SO
    lib, tab = page.lib, tab_rows(page)
    shown = []
    for r in SO.rows(lib, None):
        it = lib.get(r["shown"])
        shown.append((it, lib.values(it) or {}))
    c = SK.counts(lib, tab, shown)
    page.stock = c
    page.stock_line.setText(SK.line(c))
    names = c["two_sets"]
    page.stock_line.setToolTip(
        "On the Styles tab: the rows of the Styles tab in the Global Standards workbook, as last read.\n"
        "In the app only: styles in the app's library with no row of their name on the tab.\n"
        "In both and different: the row and the app's style do not hold the same values (rest on a row's Kept in to see which).\n"
        "In two sets with other values: names that two sets each hold with their own values"
        + (": " + ", ".join(names[:12]) + (f" and {len(names) - 12} more" if len(names) > 12 else "") if names else "") + ".\n"
        "Nothing here is changed by looking: the app's library and the Styles tab are not joined yet.")
    page.stock_line.setVisible(bool(c["tab"] or any(i["kind"] == "style" for i in lib.items)))
    return c


def rename(page, iid=None, name=None):
    """Rename...: the selected style under a new name (iid, name: tests, no dialog). Returns the style, or None."""
    ids = [iid] if iid else page.selected_ids()
    if len(ids) != 1:
        page.host.status("Select one style to rename.")
        return None
    it = page.lib.get(ids[0])
    if it is None:
        return None
    old = page.lib.base_of(it)
    tab = tab_rows(page)
    row = SK.row_of(page.lib, it, tab)
    if SK.words_own(page.lib, it):
        page.host.status(f"{old} is one of Word's own styles, and Word does not rename those. Duplicate... makes a copy under another name.")
        return None
    if name is None:
        note = (f"\nThe Styles tab keeps its row as {row['name']}: the workbook is not changed here." if row is not None else "")
        name, ok = QInputDialog.getText(page, "Rename the style", f"New name for {old} (every version of it, in every set):{note}", text=old)
        if not ok:
            return None
    new, st = SK.rename(page.lib, it["id"], name, tab)
    if st == "same":
        return new
    if new is None:
        page.host.status({"taken": "The library has a style of that name: give this one another.",
                          "words own": f"{old} is one of Word's own styles, and Word does not rename those."}.get(st, "A style needs a name."))
        return None
    now = page.lib.base_of(new)
    page.host.toast(f"{old} is now {now}" + (f"; the Styles tab still has its row as {row['name']}" if row is not None
                                             and row["name"].casefold() != now.casefold() else ""))
    diag.activity("style_renamed")
    page.fill_sets(); page.fill_rows(); page.select(new["id"])
    return new
