"""Read an ICD-O-4.xlsx sheet (Morphology or Topography) into headings, codes and terms.

Output shape (site/data/<sheet>.json):
    {"title": "MORPHOLOGY",
     "groups": [{"level": 2, "range": "801-804", "name": "Epithelial neoplasms, NOS",
                 "items": [<code> | <level-3 group>, ...]}, ...]}
    <code>  = {"code": "80000/3", "terms": [{"level": "Preferred", "text": "..."}, ...]}
    A "Bullet" term (Topography lists such as C44.3 "Skin of:") also has "parent": the index,
    within the same code's terms, of the "Related list" row it belongs to.

Everything is in file order. Text is kept exactly as in the file; only surrounding whitespace
is trimmed. Headings keep the file's levels (2 and 3); a level-3 group sits in the last level-2.
"""

from pathlib import Path

import openpyxl

HEADER = ("ICDO4", "Level", "Term")
TERM_LEVELS = ("Preferred", "Synonym", "Related")
LIST_LEVELS = ("Related list", "Bullet")


class SourceError(ValueError):
    """The source file does not have the layout the build expects."""


def _clean(value) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    value = value.strip()
    return value or None


def read_rows(path: Path, sheet: str) -> list[tuple[int, str | None, str | None, str | None]]:
    """Return (row number, code, level, term) for every row after the column header."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet not in wb.sheetnames:
            raise SourceError(f"{path.name}: no sheet {sheet!r} (found {wb.sheetnames})")
        rows = []
        header_seen = False
        for n, row in enumerate(wb[sheet].iter_rows(values_only=True), start=1):
            cells = (tuple(row) + (None, None, None))[:3]
            code, level, term = (_clean(c) for c in cells)
            if not header_seen:
                if (code, level, term) == HEADER:
                    header_seen = True
                continue
            if code is None and level is None and term is None:
                continue
            rows.append((n, code, level, term))
        if not header_seen:
            raise SourceError(f"{path.name}/{sheet}: column header {HEADER} not found")
        return rows
    finally:
        wb.close()


def parse(rows, lists: bool = False) -> tuple[dict, list[str]]:
    """Turn sheet rows into the JSON structure. Returns (data, warnings).

    lists=True allows "Related list" rows followed by their "Bullet" rows (Topography)."""
    levels = TERM_LEVELS + (LIST_LEVELS if lists else ())
    title = None
    groups: list[dict] = []
    level2 = None
    current = None  # the group that receives codes (level 2 or level 3)
    codes: dict[str, dict] = {}
    last_code = None
    warnings: list[str] = []

    for n, code, level, term in rows:
        where = f"row {n}"
        if term is None:
            raise SourceError(f"{where}: empty term")
        if level == "1":
            if title is not None or groups:
                raise SourceError(f"{where}: unexpected level-1 heading {term!r}")
            title = term
        elif level in ("2", "3"):
            group = {"level": int(level), "range": code, "name": term, "items": []}
            if level == "2":
                groups.append(group)
                level2 = group
            else:
                if level2 is None:
                    raise SourceError(f"{where}: level-3 heading {term!r} before any level-2")
                level2["items"].append(group)
            current = group
            last_code = None
        elif level in levels:
            if code is None:
                raise SourceError(f"{where}: {level} term {term!r} has no code")
            if current is None:
                raise SourceError(f"{where}: code {code} before any heading")
            if code != last_code:
                if code in codes:
                    raise SourceError(f"{where}: code {code} appears again after other codes")
                entry = {"code": code, "terms": []}
                codes[code] = entry
                current["items"].append(entry)
                last_code = code
            entry = codes[code]
            if level == "Preferred" and entry["terms"]:
                raise SourceError(f"{where}: Preferred term of {code} is not its first row")
            terms = entry["terms"]
            if level == "Bullet":
                prev = terms[-1] if terms else None
                if prev is None or prev["level"] not in LIST_LEVELS:
                    raise SourceError(
                        f"{where}: Bullet {term!r} of {code} not under a Related list"
                    )
                parent = len(terms) - 1 if prev["level"] == "Related list" else prev["parent"]
                terms.append({"level": level, "text": term, "parent": parent})
            else:
                if terms and terms[-1]["level"] == "Related list":
                    raise SourceError(f"row {n - 1}: Related list of {code} has no Bullet rows")
                terms.append({"level": level, "text": term})
        else:
            raise SourceError(f"{where}: unknown level {level!r}")

    for code, entry in codes.items():
        if entry["terms"][-1]["level"] == "Related list":
            raise SourceError(f"{code}: Related list has no Bullet rows")
        if entry["terms"][0]["level"] != "Preferred":
            warnings.append(f"{code} has no Preferred term (kept as in the file)")
    return {"title": title, "groups": groups}, warnings


def iter_codes(items):
    """Yield code entries in file order from a list of groups/items."""
    for item in items:
        if "code" in item:
            yield item
        else:
            yield from iter_codes(item["items"])


def iter_groups(groups):
    """Yield headings (level 2 and 3) in file order."""
    for g in groups:
        yield g
        yield from iter_groups([i for i in g["items"] if "name" in i])


def counts(data: dict) -> dict[str, int]:
    codes = list(iter_codes(data["groups"]))
    out = {"codes": len(codes), "headings": len(list(iter_groups(data["groups"])))}
    for level in TERM_LEVELS + LIST_LEVELS:
        out[level] = sum(t["level"] == level for c in codes for t in c["terms"])
    return out
