"""Build the citation audit workbook from ``compare/references.py``.

One row for each citation: the in-text marker, the sentence of
``docs/comparison.html`` that cites the work (read from the built document,
so the column stays exact), the full APA reference, the source type, whether the source
is open access, the quote that supports the reference, where that quote was
read, the verification status, and any open item.

Usage
-----
    python compare/make_citation_audit.py [--out docs/citation_audit.xlsx]
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from evidence import evidence
from references import REFERENCES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCUMENT = os.path.join(ROOT, "docs", "comparison.html")


def document_text(path: str = DOCUMENT) -> str:
    """The visible text of the comparison document, one space between words."""
    import html
    import re

    with open(path, encoding="utf-8") as fh:
        raw = fh.read()
    # code, tables and the reference list are not prose
    raw = re.sub(r"<(script|style|pre|table|ul class=\"reference-list\")"
                 r".*?</(script|style|pre|table|ul)>", " ", raw, flags=re.S)
    # a block boundary ends a sentence
    raw = re.sub(r"</(p|h[1-6]|li|summary|figcaption|div)>", ". ", raw)
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", raw)).split())
    text = re.sub(r"\s+([.,;:)])", r"\1", re.sub(r"\.(\s*\.)+", ".", text))
    return re.sub(r"\(\s+", "(", text)


def document_sentence(ref: dict, text: str) -> str:
    """The first sentence of the document that cites ``ref``.

    A citation is found by the first author's surname followed within a
    few words by the year, so both ``(Kendall, 1938)`` and ``Kendall
    (1938)`` count. The sentence recorded in ``references.py`` is the
    fallback when the document does not cite the work.
    """
    import re

    marker = ref["marker"]
    surname = re.split(r"[,&]", marker)[0].strip().split(" et al")[0]
    found = re.search(r"\d{4}[ab]?", marker)
    year = found.group(0) if found else ""
    pattern = re.compile(re.escape(surname) + r"[^.]{0,40}?" + re.escape(year))
    # sentence boundaries: a period followed by a space and a capital, or
    # the end; a period inside a marker or a version number is skipped
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if pattern.search(sentence):
            return sentence.strip()
    return ref["sentence"]


COLUMNS = [
    ("In-text marker", "marker", 24),
    ("Sentence in the document", "sentence", 52),
    ("Full reference (APA 7)", "apa", 70),
    ("Source type", "kind", 18),
    ("Open access", "open_access", 14),
    ("Supporting quote", "quote", 60),
    ("Where the quote was read", "location", 46),
    ("Verification status", "verified", 22),
    ("Notes", "notes", 52),
]

FONT = "Arial"


def build(path: str) -> str:
    wb = Workbook()
    ws = wb.active
    ws.title = "Citation audit"

    for col, (heading, _, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col, value=heading)
        cell.font = Font(name=FONT, bold=True, size=11)
        cell.alignment = Alignment(vertical="top", wrap_text=True)
        ws.column_dimensions[get_column_letter(col)].width = width

    text = document_text() if os.path.exists(DOCUMENT) else ""
    for row, ref in enumerate(sorted(REFERENCES, key=lambda r: r["marker"]),
                              start=2):
        values = dict(ref)
        if text:
            values["sentence"] = document_sentence(ref, text)
        for col, (_, key, _) in enumerate(COLUMNS, start=1):
            cell = ws.cell(row=row, column=col, value=values[key])
            cell.font = Font(name=FONT, size=10)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        ws.row_dimensions[row].height = 70

    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(COLUMNS)),
                                      len(REFERENCES) + 1)

    note_row = len(REFERENCES) + 3
    note = ws.cell(row=note_row, column=1,
                   value="Each row names the source that was read and the "
                         "status of the check. A row with an open item names "
                         "the part that a further check must confirm.")
    note.font = Font(name=FONT, size=10, italic=True)
    note.alignment = Alignment(vertical="top", wrap_text=True)
    ws.merge_cells(start_row=note_row, start_column=1,
                   end_row=note_row, end_column=len(COLUMNS))
    ws.row_dimensions[note_row].height = 34

    # the file's own timestamps are the recorded date of the evidence, so a
    # rebuild without a change in content writes the same bytes
    stamp = datetime.datetime.strptime(evidence()["recorded"], "%Y-%m-%d")
    wb.properties.created = stamp
    wb.properties.modified = stamp
    wb.properties.creator = "compare/make_citation_audit.py"
    wb.properties.lastModifiedBy = "compare/make_citation_audit.py"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wb.save(path)
    _stabilize(path, stamp)
    return path


def _stabilize(path: str, stamp: datetime.datetime) -> None:
    """Rewrite the workbook with fixed timestamps.

    openpyxl writes the save time into docProps/core.xml and the wall clock
    into every zip entry, so two builds of the same content differ. Both
    are set to the recorded date, so the file's bytes depend on the content
    alone.
    """
    import re
    import zipfile

    with zipfile.ZipFile(path) as src:
        entries = [(info, src.read(info.filename)) for info in src.infolist()]
    date = stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as dst:
        for info, data in entries:
            if info.filename == "docProps/core.xml":
                data = re.sub(rb"(<dcterms:modified[^>]*>)[^<]*",
                              rb"\g<1>" + date.encode(), data)
            fresh = zipfile.ZipInfo(info.filename, date_time=stamp.timetuple()[:6])
            fresh.compress_type = zipfile.ZIP_DEFLATED
            fresh.external_attr = info.external_attr
            dst.writestr(fresh, data)


def check(path: str) -> bool:
    """Whether the workbook at ``path`` holds the cells a rebuild writes.

    The comparison is by cell value, because the bytes of an xlsx file
    depend on the openpyxl and zlib versions that wrote it.
    """
    import tempfile

    from openpyxl import load_workbook

    with tempfile.TemporaryDirectory() as tmp:
        fresh = build(os.path.join(tmp, "fresh.xlsx"))
        a = load_workbook(path).active
        b = load_workbook(fresh).active
    rows_a = [[c.value for c in row] for row in a.iter_rows()]
    rows_b = [[c.value for c in row] for row in b.iter_rows()]
    if rows_a == rows_b:
        return True
    for i, (ra, rb) in enumerate(zip(rows_a, rows_b), start=1):
        if ra != rb:
            print("row %d differs:\n  committed: %r\n  rebuilt:   %r" % (i, ra, rb))
            break
    if len(rows_a) != len(rows_b):
        print("row counts differ: committed %d, rebuilt %d"
              % (len(rows_a), len(rows_b)))
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/citation_audit.xlsx")
    ap.add_argument("--check", action="store_true",
                    help="compare the cells of the workbook at --out with a "
                         "rebuild instead of writing; exit 1 on a difference")
    args = ap.parse_args()
    if args.check:
        ok = check(args.out)
        print("citation workbook %s" % ("agrees with its sources" if ok
                                        else "differs from its sources"))
        raise SystemExit(0 if ok else 1)
    print("written:", build(args.out))
    open_items = [r["marker"] for r in REFERENCES
                  if r["verified"] != "Verified"]
    if open_items:
        print("rows with an open item:", ", ".join(open_items))


if __name__ == "__main__":
    main()
