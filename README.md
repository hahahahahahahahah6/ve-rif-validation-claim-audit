# Venezuelan RIF claim audit

This tool compares selected documentation statements about the Registro de Identificacion Fiscal with static Python call evidence. It does not execute the inspected project or establish whether a number belongs to a real taxpayer. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m ve_rif_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to the `validate` or `is_valid` functions in `stdnum.ve.rif` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended number. Review findings manually.

Example statements and finding identifiers:

```text
validate rif number
no rif validation
documented-ve-rif-validation-claim-false
documented-no-ve-rif-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, an RIF has a type letter, eight digits and a check digit. The type letters are V, E, J, P and G. The library checks length, type, digit format, then checksum. Compaction strips spaces and hyphens and uppercases the input. The module exposes `validate`, `is_valid`, `compact`, `clean`, and `calc_check_digit`. This scanner does not reimplement it.

Run tests with `python3 -m unittest discover -s tests -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
