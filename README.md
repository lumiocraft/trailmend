# trailmend

[![CI](https://github.com/lumiocraft/trailmend/actions/workflows/ci.yml/badge.svg)](https://github.com/lumiocraft/trailmend/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f.svg)](LICENSE) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-2ea44f) [![Release](https://img.shields.io/github/v/release/lumiocraft/trailmend?color=555555)](https://github.com/lumiocraft/trailmend/releases)

Your Windows PATH is probably a mess. Installers add folders and never remove them. Uninstalled programs leave dead entries. The same folder shows up three times. A variable like `%JAVA_HOME%` points at nothing. And somewhere, an old `python.exe` hides the new one because its folder comes first.

`trailmend` reads your real user and system PATH and tells you exactly what is wrong. It can print a cleaned PATH, or write it for you after saving a backup.

No dependencies. Python 3.10 or newer.

## Install

Download the wheel from the [latest release](https://github.com/lumiocraft/trailmend/releases/latest), verify it against `SHA256SUMS`, then install it:

```
pip install trailmend-0.1.4-py3-none-any.whl
```

Python 3.10 or newer is required either way. The wheel needs no Git and no compiler, which is the shortest route on a Windows machine that does not have Git installed.

From a source checkout instead:

```
pip install git+https://github.com/lumiocraft/trailmend
```

## Use

```
trailmend                 # audit user and system PATH
trailmend --fix           # show the cleaned value and every entry it would remove (changes nothing)
trailmend --apply         # write the cleaned USER PATH, after showing the removals and asking for confirmation
trailmend --path "C:\a;C:\b"   # analyze any PATH string
```

With `--apply`: `--yes` skips the confirmation question, `--drop-unavailable` also removes entries on a drive or network share that is not reachable right now, and `--force` is needed to write a result that empties PATH or removes most of it.

Exit codes: `0` no problems found, `1` problems found (or nothing written), `2` usage error or a refused write.

## What it finds

- Folders that do not exist
- The same folder listed twice, even when spelled differently (`C:\Tools\`, `c:\tools`, `%SystemRoot%\System32`)
- Variables like `%JAVA_HOME%` that are not defined
- Relative entries, quotes, and empty items
- PATH longer than 2047 characters (older tools and `setx` cut it off)
- Programs hidden by an earlier folder (`python.exe` in two places: the first one wins)

## Safety

- Coverage: the registry read/write code is tested with a fake registry on every platform, and by a CI job that writes and reads back the user PATH on a disposable GitHub Windows runner. It has not been tested by the author on a personal Windows machine, so keep the backup file it writes.
- `--fix` only prints. `--apply` only touches the user PATH, never the machine PATH.
- `--apply` shows the exact list of entries it will remove, then asks you to type `yes`. Nothing is written until you do.
- `--apply` saves your old value to `path-backup-user-<time>.txt` in your home folder first, and prints where that file is.
- It refuses to write a PATH that would be empty, and refuses when the change would remove most of the entries, unless you pass `--force`.
- Entries on a drive or network share that is not reachable right now are kept. An unplugged USB disk or an offline `\\server\share` is not a dead folder, and the entry works again when the drive comes back. Use `--drop-unavailable` if you really want those removed. Use `--keep-missing` to keep folders that do not exist at all, for a PATH you are only previewing or one built for another machine.
- `%VARIABLES%` stay as variables, and the registry type stays expandable.
- Variables that are not defined are dropped, so check the printed result when you rely on a variable set later at runtime.

## Screenshots

Example output for a sample PATH (a rendered terminal, not a screenshot of a live machine). On a real Windows PC the drive-not-ready lines only appear for drives that are actually unplugged:

![Audit of a real Windows PATH](docs/audit.png)

![Cleaning a PATH](docs/fix.png)

## Develop

```
pip install -e .
python -m unittest discover -s tests -v
```

The CI runs the tests on Linux and Windows.

See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md) and [SECURITY.md](SECURITY.md).

---

Made by Lumiocraft - https://github.com/lumiocraft
