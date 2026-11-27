from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from pdfabric.split import parse_ranges, split_file


def _make_pdf(path: Path, num_pages: int) -> Path:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=100, height=200)
    with path.open("wb") as stream:
        writer.write(stream)
    return path


def _make_pdf_with_outline(path: Path, num_pages: int) -> Path:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=100, height=200)
    writer.add_outline_item("Chapter 1", 0)
    with path.open("wb") as stream:
        writer.write(stream)
    return path


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        ("10", [9]),
        ("3-5", [2, 3, 4]),
        ("5-", [4, 5, 6, 7, 8, 9]),
        ("-5", [0, 1, 2, 3, 4]),
        ("1-3,7", [0, 1, 2, 6]),
        ("1-3,2-4", [0, 1, 2, 1, 2, 3]),
    ],
)
def test_parse_ranges(spec: str, expected: list[int]) -> None:
    assert parse_ranges(spec, page_count=10) == expected


def test_parse_ranges_rejects_reversed_range() -> None:
    with pytest.raises(ValueError, match="4-3"):
        parse_ranges("4-3", page_count=10)


def test_parse_ranges_rejects_out_of_range_page() -> None:
    with pytest.raises(ValueError, match="11"):
        parse_ranges("11", page_count=10)


def test_parse_ranges_rejects_malformed_token() -> None:
    with pytest.raises(ValueError, match="abc"):
        parse_ranges("abc", page_count=10)


def test_split_file_two_groups(tmp_path: Path) -> None:
    source = _make_pdf(tmp_path / "report.pdf", 8)

    outputs = split_file(source, ["1-2", "3-4"], rest=False)

    assert outputs == [
        tmp_path / "report.part1.pdf",
        tmp_path / "report.part2.pdf",
    ]
    expected_page_count = 2
    assert len(PdfReader(outputs[0]).pages) == expected_page_count
    assert len(PdfReader(outputs[1]).pages) == expected_page_count


def test_split_file_rest_written_in_order(tmp_path: Path) -> None:
    source = _make_pdf(tmp_path / "report.pdf", 8)

    outputs = split_file(source, ["1-2", "3-4"])

    rest_output = tmp_path / "report.rest.pdf"
    assert outputs[-1] == rest_output
    reader = PdfReader(rest_output)
    expected_rest_page_count = 4
    assert len(reader.pages) == expected_rest_page_count


def test_split_file_no_rest_when_all_claimed(tmp_path: Path) -> None:
    source = _make_pdf(tmp_path / "report.pdf", 4)

    outputs = split_file(source, ["1-2", "3-4"])

    assert not (tmp_path / "report.rest.pdf").exists()
    assert outputs == [
        tmp_path / "report.part1.pdf",
        tmp_path / "report.part2.pdf",
    ]


def test_split_file_rest_disabled(tmp_path: Path) -> None:
    source = _make_pdf(tmp_path / "report.pdf", 8)

    outputs = split_file(source, ["1-2"], rest=False)

    assert not (tmp_path / "report.rest.pdf").exists()
    assert outputs == [tmp_path / "report.part1.pdf"]


def test_split_file_missing_output_dir(tmp_path: Path) -> None:
    source = _make_pdf(tmp_path / "report.pdf", 4)

    with pytest.raises(FileNotFoundError):
        split_file(source, ["1-2"], output_dir=tmp_path / "missing")


def test_split_file_existing_output_without_force(tmp_path: Path) -> None:
    source = _make_pdf(tmp_path / "report.pdf", 4)
    existing = tmp_path / "report.part1.pdf"
    existing.write_bytes(b"existing")

    with pytest.raises(FileExistsError):
        split_file(source, ["1-2", "3-4"])

    assert existing.read_bytes() == b"existing"
    assert not (tmp_path / "report.part2.pdf").exists()


def test_split_file_force_overwrites(tmp_path: Path) -> None:
    source = _make_pdf(tmp_path / "report.pdf", 4)
    existing = tmp_path / "report.part1.pdf"
    existing.write_bytes(b"existing")

    split_file(source, ["1-2", "3-4"], force=True)

    expected_page_count = 2
    assert len(PdfReader(existing).pages) == expected_page_count


def test_split_file_does_not_carry_outline(tmp_path: Path) -> None:
    source = _make_pdf_with_outline(tmp_path / "report.pdf", 4)

    outputs = split_file(source, ["1-2", "3-4"])

    for output in outputs:
        assert PdfReader(output).outline == []
