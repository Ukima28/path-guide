"""Command line entry point: `uv run pathguide <command>`."""

import argparse
import json
import sys
from pathlib import Path

from pathguide import changes, icdo, morphology, tnm, topography, who

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
DATA = ROOT / "site" / "data"
ICDO_FILE = "ICD-O-4.xlsx"
WHO_FILE = "WHO group.docx"
TNM_FILE = "tnm 9th.pdf"
ERRATA_FILE = "uicc-tnm-9-ed-errata-21-august-2026.pdf"
REVIEW = ROOT / "build" / "tnm_review.txt"
CHANGES_TITLE = "Changes vs the data before this build:"


def _dump(value, indent: str = "") -> str:
    """JSON with one line per code entry (readable diffs), nested groups indented."""
    if isinstance(value, dict) and (
        ("code" in value and "terms" in value)
        or ("text" in value and "items" not in value)
        or ("c" in value and "d" in value)
        or (len(value) == 1 and next(iter(value)) in ("p", "sub", "notes"))
    ):  # an ICD-O code entry, a WHO line without children, a TNM category / text item
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        inner = indent + " "
        parts = [f"{inner}{json.dumps(k)}: {_dump(v, inner)}" for k, v in value.items()]
        return "{\n" + ",\n".join(parts) + "\n" + indent + "}"
    if isinstance(value, list) and value:
        inner = indent + " "
        return "[\n" + ",\n".join(inner + _dump(v, inner) for v in value) + "\n" + indent + "]"
    return json.dumps(value, ensure_ascii=False)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_dump(data) + "\n", encoding="utf-8")


def save(out: Path, name: str, data) -> list[str]:
    """Write one data file; return what changed against the file that was there before."""
    path = out / name
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):  # no file yet, or not JSON: nothing to compare
        old = None
    write_json(path, data)
    return changes.report(name, old, json.loads(path.read_text(encoding="utf-8")))


ICDO_SHEETS = [  # (output file, reader)
    ("morphology.json", morphology.read_morphology),
    ("topography.json", topography.read_topography),
]


def build(sources: Path = SOURCES, out: Path = DATA) -> int:
    xlsx = sources / ICDO_FILE
    if not xlsx.exists():
        print(f"error: {xlsx} not found (copy the IARC file there)", file=sys.stderr)
        return 1
    built = []
    try:  # read everything first: nothing is written if any sheet fails
        for name, reader in ICDO_SHEETS:
            built.append((name, *reader(xlsx)))
        docx = sources / WHO_FILE
        who_built = who.read_who(docx) if docx.exists() else None
        pdf = sources / TNM_FILE
        errata = sources / ERRATA_FILE
        if pdf.exists() and not errata.exists():
            raise icdo.SourceError(f"{errata} not found (the UICC errata belong to {TNM_FILE})")
        tnm_built = tnm.read_tnm(pdf, errata) if pdf.exists() else None
    except icdo.SourceError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    report = []
    for name, data, warnings in built:
        report += save(out, name, data)
        c = icdo.counts(data)
        levels = ", ".join(
            f"{c[level]} {level}" for level in icdo.TERM_LEVELS + icdo.LIST_LEVELS if c[level]
        )
        print(f"{name}: {c['codes']} codes, {levels}, {c['headings']} headings")
        for w in warnings:
            print(f"  note: {w}")
    if tnm_built is None:
        print(f"note: {TNM_FILE} not found in {sources}: tnm.json not rebuilt")
    else:
        data, review = tnm_built
        report += save(out, "tnm.json", data)
        REVIEW.parent.mkdir(exist_ok=True)
        REVIEW.write_text("\n".join(review) + "\n", encoding="utf-8")
        sites = [s for sy in data["systems"] for s in sy["sites"]]
        parts = sum(len(s["parts"]) for s in sites)
        print(
            f"tnm.json: {len(data['systems'])} systems, {len(sites)} sites, {parts} parts, "
            f"0 unplaced lines; review list: {REVIEW.relative_to(ROOT)}"
        )
    if who_built is None:
        print(f"note: {WHO_FILE} not found in {sources}: who.json not rebuilt")
    else:
        data, stats = who_built
        report += save(out, "who.json", data)
        systems = stats["systems"]
        print(
            f"who.json: {len(systems)} systems, {sum(s['sections'] for s in systems)} sections, "
            f"{sum(s['lines'] for s in systems)} lines, {sum(s['codes'] for s in systems)} codes, "
            f"{stats['skipped']} service lines skipped, 0 unplaced"
        )
        for s in systems:
            print(
                f"  {s['name']}: {s['sections']} sections, {s['lines']} lines, {s['codes']} codes"
            )
    print("\n".join(["", CHANGES_TITLE, *report]))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pathguide", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="read sources/ and write site/data/*.json")
    args = parser.parse_args(argv)
    if args.command == "build":
        return build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
