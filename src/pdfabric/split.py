from __future__ import annotations

import re
from pathlib import Path
from typing import Optional, Union

from pypdf import PdfReader, PdfWriter

StrPath = Union[str, Path]

_SINGLE_RE = re.compile(r"^(\d+)$")
_RANGE_RE = re.compile(r"^(\d+)-(\d+)$")
_OPEN_END_RE = re.compile(r"^(\d+)-$")
_OPEN_START_RE = re.compile(r"^-(\d+)$")


def _check_page_number(page_number: int, page_count: int, token: str) -> None:
    if not (1 <= page_number <= page_count):
        raise ValueError(
            f"Page number {page_number} in {token!r} is out of range [1, {page_count}]"
        )


def parse_ranges(spec: str, page_count: int) -> list[int]:
    indices: list[int] = []
    for raw_token in spec.split(","):
        token = raw_token.strip()

        single_match = _SINGLE_RE.match(token)
        range_match = _RANGE_RE.match(token)
        open_end_match = _OPEN_END_RE.match(token)
        open_start_match = _OPEN_START_RE.match(token)

        if single_match is not None:
            page = int(single_match.group(1))
            _check_page_number(page, page_count, token)
            indices.append(page - 1)
        elif range_match is not None:
            start, end = int(range_match.group(1)), int(range_match.group(2))
            if start > end:
                raise ValueError(f"Invalid range {token!r}: start is after end")
            _check_page_number(start, page_count, token)
            _check_page_number(end, page_count, token)
            indices.extend(range(start - 1, end))
        elif open_end_match is not None:
            start = int(open_end_match.group(1))
            _check_page_number(start, page_count, token)
            indices.extend(range(start - 1, page_count))
        elif open_start_match is not None:
            end = int(open_start_match.group(1))
            _check_page_number(end, page_count, token)
            indices.extend(range(0, end))
        else:
            raise ValueError(f"Malformed page range token: {token!r}")

    return indices


def split_file(
    input_path: StrPath,
    ranges: list[str],
    output_dir: Optional[StrPath] = None,
    *,
    rest: bool = True,
    force: bool = False,
) -> list[Path]:
    input_path = Path(input_path)
    resolved_output_dir = Path(output_dir) if output_dir is not None else None
    if resolved_output_dir is not None and not resolved_output_dir.exists():
        raise FileNotFoundError(f"Output directory not found: {resolved_output_dir}")

    reader = PdfReader(input_path)
    page_count = len(reader.pages)

    groups = [parse_ranges(spec, page_count) for spec in ranges]

    stem = input_path.stem
    base_dir = (
        resolved_output_dir if resolved_output_dir is not None else input_path.parent
    )

    output_paths = [base_dir / f"{stem}.part{i}.pdf" for i in range(1, len(groups) + 1)]
    group_pages = list(groups)

    claimed = {index for group in groups for index in group}
    rest_pages = [index for index in range(page_count) if index not in claimed]
    write_rest = rest and bool(rest_pages)
    if write_rest:
        output_paths.append(base_dir / f"{stem}.rest.pdf")
        group_pages.append(rest_pages)

    if not force:
        for path in output_paths:
            if path.exists():
                raise FileExistsError(f"Output file already exists: {path}")

    for path, pages in zip(output_paths, group_pages):
        writer = PdfWriter()
        writer.append(reader, pages=pages, import_outline=False)
        with path.open("wb") as stream:
            writer.write(stream)

    return output_paths
