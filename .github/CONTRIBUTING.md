# Contributing to corrplotpy

## Reporting a problem and asking for help

Bug reports, questions, and feature requests go to the issue tracker at https://github.com/rowanterra/corrplotpy/issues, which has a form for bug reports and one for questions. Please report a suspected security vulnerability by email as `SECURITY.md` describes, not in a public issue.

## Branches and pull requests

1. Create a feature branch from `main`.
2. Push the branch and open a pull request into `main`.
3. Fix any CI failure before merging.

## Tests

The commands are the same on Windows, macOS, and Linux:

```
pip install -e ".[dev]"
pytest -q
ruff check corrplotpy compare tests examples
mypy corrplotpy compare tests examples
```

The tests use values recorded from R and do not need R. The tests of the style builder need Node.js and are skipped without it. `docs/checks.md` lists every command that CI runs, and `tests/test_platforms.py` contains the tests for behavior that differs between operating systems and matplotlib backends.

## Files that a script writes

`README.md`, `docs/comparison.html`, `docs/builder_data.json`, and `docs/evidence.tex` are written by scripts in `compare/`, and CI fails when one of them differs from a new build. A change to the README is made in `compare/make_docs.py`, and a change to the comparison document in `compare/prose.py` or `compare/make_docs.py`. `python compare/make_docs.py` then writes both files.

## Agreement with R

corrplotpy follows R corrplot 0.95. A change to a default value, an ordering, a p-value, or a symbol size needs a comparison with R, which the scripts under "Comparisons with R" in `docs/checks.md` make. The README section "Differences from R" lists the intended differences.

## Code of conduct

Contributors follow the Contributor Covenant, version 2.1, in `.github/CODE_OF_CONDUCT.md`.
