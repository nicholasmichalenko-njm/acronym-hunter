"""What a Quick Part is called and where it sits in Word (QP-1, open item 269): the part of the template library that a
rename, a new category or another Word menu changes. templatelib.Library has these as its own. All of them are kept on
the item, for every version of the part; the part's own file and its values stay as they came, so the part is still
found in its file by the name it has there. Nothing leaves the PC."""


class PartNames:
    def rename_family(self, i, new):
        """Every version of the Quick Part takes the name. False when another Quick Part has it."""
        iid = i["id"]
        if self.name_taken(iid, new):
            return False
        old = self.base_of(i)
        for x in self.family(iid):
            if old.casefold() != new.casefold():    # the file it came from, read again, still finds it by its old name
                x["was"] = [w for w in x.get("was") or [] if w.casefold() not in (old.casefold(), new.casefold())] + [old]
            x["base_name"] = new
            x["name"] = new if int(x.get("version") or 1) == 1 else f"{new} v{x['version']}"
        return True

    def placed(self, ids=None):
        """[[id, name, menu]] of the Quick Parts renamed or moved here (of these ids): what a made template is held
        against, so it says it needs making again. [] while none was, so a template made before still reads as it did."""
        return sorted([i["id"], self.base_of(i), i.get("menu") or {}] for i in self.items
                      if i["kind"] == "quickpart" and (i.get("was") or i.get("menu")) and (ids is None or i["id"] in ids))

    def name_taken(self, iid, name):
        """True when another Quick Part has this name."""
        i = self.get(iid) or {}
        return any(x["kind"] == "quickpart" and x.get("family") != i.get("family") and self.base_of(x).casefold() == name.casefold()
                   for x in self.items)

    # ------------------------------------------------------------ QP-1: where a Quick Part sits in Word's menus
    def menu_of(self, item):
        """(category, gallery) a Quick Part has in Word: the ones set on its row, else its file's."""
        m, v = item.get("menu") or {}, None
        if "category" not in m or "gallery" not in m:
            v = self.values(item) or {}
        return (m["category"] if "category" in m else v.get("category") or ""), (m["gallery"] if "gallery" in m else v.get("gallery") or "")

    def set_menu(self, iid, category=None, gallery=None):
        """The category and the Word menu (a gallery name) of a Quick Part, on every version of it; None leaves one as
        it is. The part's own file is not changed, so its values still say where the part is found in it."""
        i = self.get(iid)
        if i is None or i["kind"] != "quickpart":
            return False
        for x in self.family(iid):
            m = x.setdefault("menu", {})
            if category is not None:
                m["category"] = " ".join(str(category).split())[:80]
            if gallery is not None:
                m["gallery"] = str(gallery)
        self.save()
        return True
