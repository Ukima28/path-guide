"""Change report: what a build changed in site/data/*.json (SPEC "Data").

Each data file is turned into places (an ICD-O code, a WHO section, a TNM block), each with its
lines in file order; the lines carry every value of the file. Places and lines are then compared:
`+` added, `-` removed, `~` changed (old → new), "(moved)" same line at another position.
"""

import json
from difflib import SequenceMatcher
from typing import NamedTuple


class Line(NamedTuple):
    key: str  # what the line is: term level, WHO code, TNM category, "note"...
    text: str
    attrs: tuple = ()  # (name, value as text) of everything else, e.g. nesting depth


ATTR_NAMES = {"l": "level", "x": "column", "n": "joined rows"}


def _attrs(node: dict, *known: str) -> tuple:
    return tuple(
        (ATTR_NAMES.get(k, k), v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
        for k, v in node.items()
        if k not in known
    )


def _icdo_places(data: dict):
    headings = []
    yield "file", [Line("title", data["title"])]
    yield "headings", headings

    def walk(items, path):
        for it in items:
            if "code" not in it:
                headings.append(Line(it["range"] or "", it["name"], (("level", str(it["level"])),)))
                name = " ".join(x for x in (it["range"], it["name"]) if x)
                yield from walk(it["items"], [*path, name])
                continue
            lines = [Line("group", " > ".join(path))]
            for t in it["terms"]:
                attrs = _attrs(t, "level", "text", "parent")
                if "parent" in t:  # the list row by its text: its number shifts with new terms
                    n = t["parent"]
                    ok = isinstance(n, int) and n < len(it["terms"])
                    attrs += (("list", it["terms"][n]["text"] if ok else str(n)),)
                lines.append(Line(t["level"], t["text"], attrs))
            yield it["code"], lines

    yield from walk(data["groups"], [])


def _who_places(data: dict):
    yield "file", [Line("title", data["title"])]

    def walk(items, depth):
        for it in items:
            attrs = (("depth", str(depth)), *_attrs(it, "code", "text", "items"))
            yield Line(it.get("code", ""), it["text"], attrs)
            yield from walk(it.get("items", []), depth + 1)

    for s in data["systems"]:
        yield s["name"], [Line("title", s["title"] or "")]
        for sec in s["sections"]:
            head = [Line("section", sec["title"], _attrs(sec, "title", "items"))]
            yield f"{s['name']} | {sec['title']}", head + list(walk(sec["items"], 0))


def _tnm_lines(items):
    for it in items:
        if "c" in it:
            yield Line(it["c"], it["d"], _attrs(it, "c", "d"))
        elif "notes" in it:
            yield from (Line("note", n) for n in it["notes"])
        else:  # {"p": text}, {"sub": heading}, {"table": ...}
            for k, v in it.items():
                name = {"p": "text", "sub": "heading"}.get(k, k)
                yield Line(name, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))


def _tnm_places(data: dict):
    for sy in data["systems"]:
        for s in sy["sites"]:
            place = f"{sy['name']} | {s['name']}"
            parts = [Line("part", p["name"]) for p in s["parts"]]
            yield place, [Line("page", str(s["page"])), *parts]
            for p in [{"name": "", "blocks": s["blocks"]}, *s["parts"]]:
                here = f"{place} | {p['name']}" if p["name"] else place
                if "intro" in p:
                    yield f"{here} | intro", [Line("text", t) for t in p["intro"]]
                for b in p["blocks"]:
                    lines = [Line("columns", json.dumps(b["cols"]))] if "cols" in b else []
                    yield f"{here} | {b['h']}", lines + list(_tnm_lines(b["items"]))


READERS = {
    "morphology.json": _icdo_places,
    "topography.json": _icdo_places,
    "who.json": _who_places,
    "tnm.json": _tnm_places,
}


def _places(name: str, data: dict) -> dict[str, list[Line]]:
    out: dict[str, list[Line]] = {}
    for place, lines in READERS[name](data):
        key, n = place, 2
        while key in out:  # two places of one name: number them, so none is lost
            key, n = f"{place} ({n})", n + 1
        out[key] = lines
    return out


def _show(line: Line, attrs: tuple = ()) -> str:
    text = line.text.replace("\n", " ⏎ ")
    shown = "".join(f" [{k}: {v}]" for k, v in attrs)
    return (f"{line.key}: {text}" if line.key else text) + shown


def _shown_attrs(line: Line) -> tuple:
    return tuple(a for a in line.attrs if a[0] == "column")


def _attr_changes(old: Line, new: Line) -> tuple:
    a, b = dict(old.attrs), dict(new.attrs)
    return tuple(
        (k, f"{a.get(k)} → {b.get(k)}") for k in dict.fromkeys([*a, *b]) if a.get(k) != b.get(k)
    )


def _changed(old: Line, new: Line) -> list[str]:
    attrs = _attr_changes(old, new)
    if old.text == new.text:
        key = old.key if old.key == new.key else f"{old.key or '–'} → {new.key or '–'}"
        return [f"    ~ {_show(new._replace(key=key), attrs)}"]
    first = f"    ~ {_show(old)}"
    key = new.key if new.key != old.key else ""
    return [first, f"        → {_show(new._replace(key=key), attrs)}"]


def _opcodes(old: list, new: list):
    return [
        op
        for op in SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
        if op[0] != "equal"
    ]


def _compare(old: list[Line], new: list[Line], count: dict[str, int]) -> list[str]:
    """Report lines for one place that exists before and after."""
    gone, come = {}, {}  # index -> (number of the difference, where it stands in the new list)
    for n, (_, i1, i2, j1, j2) in enumerate(_opcodes(old, new)):
        gone.update({i: (n, j1) for i in range(i1, i2)})
        come.update({j: (n, j) for j in range(j1, j2)})
    events = []

    def pair(same, kind: str):
        for i in list(gone):
            for j in list(come):
                if same(i, j):
                    out = (
                        [f"    {_show(new[j])} (moved)"]
                        if kind == "moved"
                        else _changed(old[i], new[j])
                    )
                    events.append((j, 1, out))
                    count[kind] += 1
                    del gone[i], come[j]
                    break

    def only_one(value, field: str) -> bool:
        return all([getattr(x, field) for x in lines].count(value) == 1 for lines in (old, new))

    def near(i, j, field: str) -> bool:
        """Same key (or text), and surely the same line: in one difference, or the only one."""
        value = getattr(old[i], field)
        if value != getattr(new[j], field):
            return False
        return gone[i][0] == come[j][0] or bool(value) and only_one(value, field)

    pair(lambda i, j: old[i] == new[j], "moved")
    pair(lambda i, j: near(i, j, "text"), "changed")
    pair(lambda i, j: near(i, j, "key"), "changed")
    for i, (_, at) in gone.items():
        events.append((at, 0, [f"    - {_show(old[i], _shown_attrs(old[i]))}"]))
        count["removed"] += 1
    for j in come:
        events.append((j, 1, [f"    + {_show(new[j], _shown_attrs(new[j]))}"]))
        count["added"] += 1
    return [line for _, _, out in sorted(events, key=lambda e: e[:2]) for line in out]


def report(name: str, old: dict | None, new: dict) -> list[str]:
    """The changes from `old` to `new` data of one file, ready to print."""
    if old is None:
        return [f"{name}: new file, nothing to compare"]
    if old == new:
        return [f"{name}: no changes"]
    a, b = _places(name, old), _places(name, new)
    count = dict.fromkeys(("added", "removed", "changed", "moved"), 0)
    out: list[str] = []

    def whole(place: str, lines: list[Line], sign: str, word: str, kind: str):
        out.append(f"  {place} ({word})")
        out.extend(f"    {sign} {_show(x, _shown_attrs(x))}" for x in lines)
        count[kind] += len(lines)

    before, after = list(a), list(b)
    for tag, i1, i2, j1, j2 in SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        for place in before[i1:i2]:
            if place not in b:
                whole(place, a[place], "-", "removed", "removed")
        for place in after[j1:j2]:
            if place not in a:
                whole(place, b[place], "+", "new", "added")
                continue
            moved = tag != "equal"
            lines = _compare(a[place], b[place], count)
            if moved or lines:
                out.append(f"  {place}" + (" (moved)" if moved else ""))
                out += lines
            count["moved"] += moved
    if not out:
        return [f"{name}: changed", "  only the structure of the file differs, no line does"]
    total = ", ".join(f"{n} {kind}" for kind, n in count.items() if n)
    return [f"{name}: {total}", *out]
