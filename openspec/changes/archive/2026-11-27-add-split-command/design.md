# Design

## Context

`pdfabric` currently has two subcommands, `merge` and `compress`, each with a thin `cli.py` wrapper around a plain-function engine in its own module (`merge.py`, `compress.py`). Both engines take `StrPath` arguments, validate with built-in exceptions (`FileNotFoundError`, `ValueError`, `FileExistsError`), compute a default output path when none is given, and refuse to overwrite an existing output unless forced. `pypdf.PdfWriter.append()` already accepts a `pages: list[int]` of arbitrary (possibly repeated, possibly unordered) 0-based page indices, which is sufficient to build each group's output without needing any lower-level page-copying logic. See proposal.md for why this command is being added.

## Goals / Non-Goals

**Goals:**
- Reuse the existing engine/CLI split (`split.py` + a `split` command in `cli.py`), matching the error-handling and output-path conventions already established by `merge.py`/`compress.py`.
- Keep the page-range parser a small, pure, independently testable unit, since it's the part most likely to need edge-case test coverage.
- Guarantee all-or-nothing writes: either every computed output path is safe to write and all files are produced, or none are.

**Non-Goals:**
- Preserving or remapping the source outline/bookmarks into split outputs (explicitly out of scope per proposal.md).
- Supporting reversed ranges (`4-3`) or any range syntax beyond what's in specs/pdf-split/spec.md.
- Letting the caller customize per-file output names (only the directory is configurable; names are the fixed `part<N>`/`rest` scheme).

## Decisions

**Parse to one `list[list[int]]` of 0-based indices, one list per group, before touching the filesystem.**
A pure function `parse_ranges(spec: str, page_count: int) -> list[int]` turns one `RANGE` CLI argument into a sorted-by-appearance (not deduplicated) list of 0-based page indices, validating against `page_count` so out-of-range pages are caught immediately. Running this for every group up front - before any `PdfWriter` or file I/O - means a malformed or out-of-range token in the *last* group still aborts before the *first* group's file is written. Alternative considered: validate lazily while writing each group in turn; rejected because it would require tracking which already-written files to roll back on a later failure.

**Compute the rest group as a set difference, not a second parse pass.**
`rest = [i for i in range(page_count) if i not in union_of_all_selected]`. This is a plain set-membership computation over the already-parsed groups, so "rest" never has its own range syntax to parse or validate.

**Resolve every output path, and check all of them for existence, before constructing any `PdfWriter`.**
Mirrors `merge_directory`'s and `compress_file`'s existing "resolve target -> check overwrite -> only then do work" ordering, extended from one path to N paths. If any of the N resolved paths exists and `force` is false, raise before any `PdfWriter.write()` call runs, so a conflict on file 3 of 4 can't leave files 1-2 written and 3-4 missing.

**Build each output with `PdfWriter(); writer.append(reader, pages=indices)` per group, from one shared `PdfReader`.**
One `PdfReader` is opened on the source once and reused across all groups and the rest file (cheaper than re-opening per output, and keeps page-count validation and the actual writes looking at the same parsed document). `append(..., import_outline=False)` is used explicitly for every output, rather than leaving pypdf's default (`True`) in place, since an imported outline would reference pages by position in the *original* document, not the subset - carrying it over would silently produce dangling or mis-pointing bookmarks in a file that only has a handful of the original pages.

**CLI: `RANGE` is `nargs=-1` (one or more required), `--output-dir/-o` replaces the file-targeted `-o` used by `merge`/`compress`.**
`split` has no single natural output path to default `-o` to, so it's redefined here as a directory (consistent short flag, different semantics - called out explicitly in the proposal and in the README update). Click enforces "at least one RANGE" via a custom check after `nargs=-1` (which alone would accept zero), raising the same `ClickException`-clean-error path as other validation failures.

## Risks / Trade-offs

- **`-o` means a file for `merge`/`compress` but a directory for `split`.** -> Mitigated by documenting it clearly in `--help` text and the README; there's no naming alternative that stays both short and unambiguous given `split` inherently has multiple outputs.
- **Index-based default names (`part1`, `part2`) don't say which pages they contain.** -> Accepted trade-off from the proposal (chosen over range-based names for robustness with complex comma specs); the command's output already tells the user which file is which when it runs, and `--help`/README show the convention.
- **Holding one `PdfReader` open across all group writes plus the rest file.** -> No different in kind from `merge.py`'s existing per-file `PdfReader` usage; `pypdf` readers are read-only and safe to reuse for multiple `append()` calls.
