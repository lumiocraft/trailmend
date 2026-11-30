# Changelog

## 0.1.2

- Data-loss guardrails for `--apply`: it now lists every entry it will remove, asks for confirmation (`--yes` to skip), refuses to write an empty PATH, and refuses changes that would remove most of the entries unless `--force` is passed.
- Entries on a drive or network share that is not reachable right now are reported separately and kept by default (`--drop-unavailable` removes them).
- README: the wheel is the first install option (no Git needed, Python 3.10+ still required), plus documented exit codes and the new flags.

## 0.1.1

- Release workflow: tagged versions now build a wheel and source archive and publish them with a SHA256SUMS file.
- README badges, CONTRIBUTING and SECURITY notes.
- Package metadata (authors, project URLs) and an accurate minimum Python version (3.10, the oldest version in CI).

## 0.1.0

- First release: Windows PATH auditor and cleaner.
