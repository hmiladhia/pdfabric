# Tasks

## 1. Page-range parsing

- [x] 1.1 In a new `src/pdfabric/split.py`, implement `parse_ranges(spec: str, page_count: int) -> list[int]` covering single pages, inclusive ranges (`3-5`), and open-ended ranges (`5-`, `-5`); verify with unit tests covering each token form plus comma-joined combinations (e.g. `1-3,7`), including duplicate/overlapping indices appearing in order.
- [x] 1.2 Add validation to `parse_ranges` for a reversed range (`4-3`), a page number outside `[1, page_count]`, and a malformed token, each raising `ValueError` with a message identifying the problem; verify with unit tests asserting the exception and message content for each case.

## 2. Group/rest computation and file writing

- [x] 2.1 Implement `split_file(input_path, ranges: list[str], output_dir=None, *, rest=True, force=False) -> list[Path]` in `split.py`: open one `PdfReader`, parse each range spec with `parse_ranges` against the reader's page count, and resolve `<stem>.part<N>.pdf` output paths for each group (sibling of `input_path`, or inside `output_dir` if given); verify with a unit test that two groups produce two correctly-named files with the right pages.
- [x] 2.2 Compute the rest group as the set of page indices not claimed by any group, resolve `<stem>.rest.pdf`, and skip writing it when it's empty or `rest=False`; verify with unit tests for: rest written with correct pages and order, rest omitted when all pages are claimed, and rest omitted when `rest=False`.
- [x] 2.3 Validate `output_dir` exists (raise `FileNotFoundError` naming it if not) and check every resolved output path for an existing file before writing any of them, raising `FileExistsError` naming the conflicting path when `force=False`; verify with unit tests for a missing output directory and for a pre-existing output file (asserting no file was written/modified), plus a `force=True` test asserting existing files are overwritten.
- [x] 2.4 Write each group/rest output via `PdfWriter(); writer.append(reader, pages=indices, import_outline=False)`; verify with a unit test that an output file produced from a source PDF with an outline has an empty outline of its own.

## 3. CLI command

- [x] 3.1 Add a `pdfabric split INPUT RANGE...` command to `src/pdfabric/cli.py` (`RANGE` as `nargs=-1`, rejecting zero arguments with a clean `click.ClickException`) with `-o/--output-dir`, `-f/--force`, and `--rest/--no-rest` (default on) options, calling `split_file` and converting `ValueError`/`FileNotFoundError`/`FileExistsError` to `click.ClickException`; verify with CLI tests (`CliRunner`) for: default invocation producing the expected files, `--output-dir`, `-f`, `--no-rest`, and a missing-`RANGE` invocation all behaving as specified.
- [x] 3.2 Add CLI tests asserting clean (non-traceback) failures for an invalid range, an out-of-range page, a missing output directory, and an existing output without `-f`, mirroring the existing error-handling tests in `tests/test_cli.py` for `merge`/`compress`.

## 4. Documentation

- [x] 4.1 Add a "Split" section to `README.md` alongside "Merge" and "Compress", documenting the range syntax, default naming/location, and the `-o/--output-dir`, `-f/--force`, `--rest/--no-rest` options, with an example command; verify by re-reading the section against the spec's CLI scenarios for accuracy.
