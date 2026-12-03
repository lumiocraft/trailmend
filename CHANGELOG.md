# Changelog

## 0.1.5

- Fix: the `[given]` line counted only non-empty items, so a PATH with an empty item reported one entry fewer than the cleanup preview ("9 entries" but "remove 5 of 10"). Both lines now count every entry, the empty one included, and the README screenshots were re-rendered from the fixed build.

## 0.1.4 - 2026-12-03

Release re-cut so the download file names match the product name. No code change from the previous version.

## 0.1.3

- Fix: `--apply` on Windows now plans and writes only the user PATH. Before, the machine PATH was planned too, so a refusal for the machine PATH could print "Nothing was written" and exit 2 after the user PATH had already been written. The machine PATH is reported, never written.
- Refusal messages now say "Nothing was written to this PATH".
- Regression tests for user write plus machine refusal, machine never written, and user refusal (fake registry, the real PATH is never touched).
- CI: a Windows-only job runs the real registry write on the disposable runner's own user PATH and reads it back.
- Honest coverage note in the README: the registry write is exercised only by that CI job and by mocked tests; it was not run on a personal Windows machine by the author.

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
