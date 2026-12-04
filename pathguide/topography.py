"""ICD-O-4 Topography sheet -> site/data/topography.json (see pathguide.icdo for the shape).

Topography adds "Related list" rows (e.g. C44.3 "Skin of:") with their "Bullet" rows."""

from pathlib import Path

from pathguide.icdo import SourceError, counts, iter_codes, iter_groups, parse, read_rows

SHEET = "Topography"
__all__ = ["SHEET", "SourceError", "counts", "iter_codes", "iter_groups", "read_topography"]


def read_topography(path: Path) -> tuple[dict, list[str]]:
    return parse(read_rows(path, SHEET), lists=True)
