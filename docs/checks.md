# Checks

The commands below are the ones `.github/workflows/tests.yml` runs on every
push and pull request and `.github/workflows/publish.yml` runs before an
upload to PyPI. `tests/test_parity.py::test_checks_record_matches_workflows`
fails when a command here differs from the workflow files. The
`paper/` folder is not in the repository, so the paper scripts are checked
by hand with the same commands and `paper` added to the paths.

## Tests

```
pytest -q
python -m pytest --doctest-modules corrplotpy -q
node --check compare/builder.js
```

`pytest -q` runs on Python 3.10, 3.11, 3.12, 3.13, and 3.14 on Linux and
on 3.10 and 3.14 on macOS and Windows, with the current releases of the
dependencies. A second job runs `pytest -q` on Python 3.10 with the declared
floors, numpy 1.24.4, scipy 1.10.1, pandas 2.0.3, and matplotlib 3.7.5.

The source distribution on PyPI holds the package and the tests but not
`docs/` or `compare/`, so the tests that read the comparison assets skip
there. A run from the sdist reports skipped tests, not failures.

## Lint and types

```
ruff check corrplotpy compare tests examples
mypy corrplotpy compare tests examples
```

Ruff runs the rules `E4`, `E7`, `E9`, `F`, `I`, `RUF100`, `B006`, and `B008`
at ruff 0.15. mypy runs at mypy 1.20 with `ignore_missing_imports` and
`check_untyped_defs`, so the bodies of unannotated functions are checked
as well; the package ships `py.typed`, and the public signatures that are
annotated are the typing contract.

## Generated files

```
python compare/make_builder_data.py
python compare/make_docs.py
python compare/evidence.py
python compare/make_citation_audit.py
git diff --exit-code -- README.md docs/builder_data.json docs/comparison.html docs/evidence.tex docs/citation_audit.xlsx
```

The README, builder data, comparison document, citation workbook, and the
numbers the paper reads are regenerated and must not differ from the
committed files. The workbook's timestamps are the recorded date of the
evidence, so a rebuild without a change in content writes the same bytes.
The figures in `docs/` depend on the installed fonts and are outside this
check.

## Package

```
python -m build
python -m twine check dist/*
```

The package version, the version in `CITATION.cff`, and the release tag
must agree before the publish workflow uploads.

## Comparisons with R

The comparison scripts need R with corrplot 0.95 and are run by hand before
a release; CI does not run them. They write `docs/tests_parity.json`,
`docs/vignette_parity.json`, and `docs/examples_parity.json`, and a test
checks that the recorded package version is the released version.

```
python compare/run_vignette.py
python compare/compare_values.py
python compare/compare_tests.py
```
