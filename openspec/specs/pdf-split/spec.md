# pdf-split Specification

## Purpose

Partitioning a single PDF into multiple output PDFs along caller-specified page-range groups, with an optional catch-all file for any pages not claimed by a group, available as both a Python library call and a `pdfabric split` CLI command.

## Requirements

### Requirement: Partition a PDF into one output file per page-range group
The system SHALL accept one or more page-range groups for a source PDF and SHALL write one output PDF per group, containing exactly the pages selected by that group's pages, in the order the group selects them.

#### Scenario: Two groups produce two output files
- **WHEN** splitting an 8-page PDF with groups `1-2` and `3-4`
- **THEN** one output file contains pages 1 and 2, and a second output file contains pages 3 and 4

#### Scenario: A group may union multiple ranges and single pages
- **WHEN** a group is given as a comma-joined list of page numbers and ranges, e.g. `1-3,7`
- **THEN** the output file for that group contains the union of all the selected pages: 1, 2, 3, and 7

#### Scenario: A page may belong to more than one group
- **WHEN** two groups' page selections overlap, e.g. `1-3` and `2-5`
- **THEN** each group's output file independently contains its own selected pages, including the pages present in both selections

### Requirement: Page-range syntax
The system SHALL parse each group as a comma-joined list of tokens, where each token is a single 1-based page number, an inclusive range `start-end` with `start <= end`, or an open-ended range `start-` (to the last page) or `-end` (from the first page). The system SHALL reject a token outside this syntax, a range with `start > end`, or a page number outside `[1, page_count]`, failing the entire operation without writing any output file.

#### Scenario: Single page number
- **WHEN** a group is `10`
- **THEN** the group selects page 10 only

#### Scenario: Inclusive range
- **WHEN** a group is `3-5`
- **THEN** the group selects pages 3, 4, and 5

#### Scenario: Open-ended range to the last page
- **WHEN** a group is `5-` on a 10-page document
- **THEN** the group selects pages 5 through 10

#### Scenario: Open-ended range from the first page
- **WHEN** a group is `-5`
- **THEN** the group selects pages 1 through 5

#### Scenario: Reversed range is rejected
- **WHEN** a group contains a token like `4-3` where `start > end`
- **THEN** the operation fails with an error identifying the invalid range, and no output file is written

#### Scenario: Out-of-range page number is rejected
- **WHEN** a group references a page number less than 1 or greater than the document's page count
- **THEN** the operation fails with an error identifying the out-of-range page, and no output file is written

#### Scenario: Malformed token is rejected
- **WHEN** a group contains a token that is not a valid page number or range
- **THEN** the operation fails with an error identifying the malformed token, and no output file is written

### Requirement: Catch-all file for unclaimed pages
The system SHALL, by default, write one additional output file ("rest") containing every page not selected by any group, in ascending document order, and SHALL allow this behavior to be disabled. When every page is claimed by at least one group, or the rest behavior is disabled, the system SHALL NOT write a rest file.

#### Scenario: Rest file contains unclaimed pages in ascending order
- **WHEN** splitting an 8-page document with groups `1-2` and `3-4`
- **THEN** a rest output file is written containing pages 5, 6, 7, and 8, in that order

#### Scenario: No rest file when every page is claimed
- **WHEN** the union of all groups' selected pages covers every page in the document
- **THEN** no rest output file is written

#### Scenario: Rest file can be disabled
- **WHEN** the caller disables the rest behavior
- **THEN** no rest output file is written, regardless of whether any pages were unclaimed

### Requirement: Default output file naming and location
When no explicit output directory is given, the system SHALL write each output file as a sibling of the source file. Each group's output file SHALL be named `<stem>.part<N>.pdf`, where `<N>` is the group's 1-based position among the groups given, and `<stem>` is the source file's name without extension. The rest file, if written, SHALL be named `<stem>.rest.pdf`.

#### Scenario: Default names for two groups and a rest file
- **WHEN** splitting `/docs/report.pdf` with groups `1-2` and `3-4`, and the rest file is not disabled
- **THEN** the outputs are `/docs/report.part1.pdf`, `/docs/report.part2.pdf`, and `/docs/report.rest.pdf`

#### Scenario: Explicit output directory
- **WHEN** the caller gives an explicit output directory
- **THEN** every output file is written into that directory instead of next to the source file, using the same naming scheme

#### Scenario: Explicit output directory must already exist
- **WHEN** the caller gives an explicit output directory that does not exist
- **THEN** the operation fails with an error identifying the missing directory, and no output file is written

### Requirement: Overwrite protection across all outputs
Before writing any output file, the system SHALL check every output file's target path. If any of those paths already exists and the caller has not requested a forced overwrite, the system SHALL fail the entire operation without writing or modifying any file. If the caller has requested a forced overwrite, every existing file at a target path SHALL be replaced.

#### Scenario: Any existing output blocks the whole split by default
- **WHEN** at least one of the resolved output paths already exists and the caller has not requested a forced overwrite
- **THEN** the operation fails with an error identifying that output already exists, and every existing file at any of the resolved paths is left unmodified

#### Scenario: Forced overwrite replaces every existing output
- **WHEN** one or more of the resolved output paths already exist and the caller has requested a forced overwrite
- **THEN** each existing file at a resolved path is replaced with its newly written output

### Requirement: Source outline is not carried into split outputs
The system SHALL NOT copy the source PDF's outline (bookmarks) into any output file produced by a split.

#### Scenario: Split output has no inherited outline entries
- **WHEN** a source PDF with an outline is split into group and rest files
- **THEN** none of the output files contain outline entries copied from the source

### Requirement: CLI command for splitting a PDF
The system SHALL expose the split capability as a `pdfabric split INPUT RANGE...` command, requiring at least one `RANGE` argument, with options controlling the output directory, overwrite, and the rest file.

#### Scenario: Default invocation with two groups
- **WHEN** a user runs `pdfabric split INPUT 1-2 3-4` with no other options
- **THEN** the command writes `part1`, `part2`, and (if non-empty) `rest` output files next to `INPUT`, failing without overwriting if any of those paths already exist

#### Scenario: Explicit output directory via CLI
- **WHEN** a user runs `pdfabric split INPUT RANGE... -o/--output-dir DIR`
- **THEN** all output files are written into `DIR` instead of next to `INPUT`

#### Scenario: Forced overwrite via CLI
- **WHEN** a user runs `pdfabric split INPUT RANGE... -f/--force` and one or more target output paths already exist
- **THEN** the existing files are overwritten instead of the command failing

#### Scenario: Rest file disabled via CLI
- **WHEN** a user runs `pdfabric split INPUT RANGE... --no-rest`
- **THEN** only the group output files are written; no rest file is written even if pages remain unclaimed

#### Scenario: Command reports errors clearly and exits non-zero
- **WHEN** the underlying split fails for any reason (invalid range syntax, out-of-range page, missing output directory, existing output without `--force`)
- **THEN** the CLI prints a clear, user-facing error message and exits with a non-zero status, without a Python traceback
