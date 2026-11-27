# Proposal

## Why

pdfabric can merge PDFs into one and compress one, but has no way to pull a document apart into several files along page boundaries the user chooses. A `split` command fills that gap: given one or more page-range groups, it partitions a PDF into one output file per group, plus an optional file for whatever pages weren't claimed by any group.

## What Changes

- Add a new `pdfabric split INPUT RANGE...` CLI command and a corresponding `split_file` library function.
- Each `RANGE` argument (one or more required) defines one output group: a comma-joined list of 1-based page numbers and/or inclusive ranges (`3-4`), with open-ended shorthand (`5-` to the last page, `-5` from the first page). No reversed ranges (`4-3`).
- Pages not claimed by any group are written to an additional "rest" output file, in ascending document order, unless that file would be empty or the caller disables it.
- Default output file names are index-based (`<stem>.part1.pdf`, `<stem>.part2.pdf`, ..., `<stem>.rest.pdf`), written next to `INPUT` by default or into a caller-specified directory.
- All target output paths are validated up front (valid page numbers, no accidental overwrite) before any file is written, so a failure leaves no partial output.
- Source outline/bookmarks are not carried into the split outputs.
- CLI options: `-o/--output-dir DIR` (must already exist), `-f/--force` (allow overwriting existing files), `--rest/--no-rest` (default: on).

## Capabilities

### New Capabilities
- `pdf-split`: Partitioning a single PDF into multiple output PDFs by caller-specified page-range groups, with an optional catch-all file for unclaimed pages, available as both a Python library call and a `pdfabric split` CLI command.

### Modified Capabilities
(none - `pdf-merge` and `pdf-compress` requirements are unaffected)

## Impact

- New module `src/pdfabric/split.py` (page-range parsing, group/rest computation, output writing), mirroring the shape of `merge.py`/`compress.py`.
- New `split` command registered in `src/pdfabric/cli.py`.
- New tests in `tests/test_split.py`.
- README gets a new "Split" usage section alongside "Merge" and "Compress".
- No changes to existing `merge`/`compress` behavior or their specs.
