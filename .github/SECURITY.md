# Security

## Reporting a vulnerability

Please report a suspected vulnerability by email to the maintainer listed in `CITATION.cff`, not in a public issue. A useful report names the version or commit and contains the shortest code that shows the problem.

## Supported versions

Fixes are made on `main` and released from `main`. Earlier releases do not receive fixes.

## Scope

corrplotpy draws a matrix that the calling program passes in. The package opens no network connection, runs no other program, and writes a file only when `save()` or `savefig()` is called with a path.

Releases are uploaded to PyPI by `.github/workflows/publish.yml` through trusted publishing, so no upload token is stored in the repository.
