"""ICD-O-4 Morphology sheet -> site/data/morphology.json (see pathguide.icdo for the shape)."""

from pathlib import Path

from pathguide.icdo import SourceError, counts, iter_codes, iter_groups, parse, read_rows

SHEET = "Morphology"
__all__ = ["SHEET", "SourceError", "counts", "iter_codes", "iter_groups", "read_morphology"]


def read_morphology(path: Path) -> tuple[dict, list[str]]:
    return parse(read_rows(path, SHEET))
