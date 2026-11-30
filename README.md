# lumio-winpath

Your Windows PATH is probably a mess. Installers add folders and never remove them. Uninstalled programs leave dead entries. The same folder shows up three times. A variable like `%JAVA_HOME%` points at nothing. And somewhere, an old `python.exe` hides the new one because its folder comes first.

`lumio-winpath` reads your real user and system PATH and tells you exactly what is wrong. It can print a cleaned PATH, or write it for you after saving a backup.

No dependencies. Python 3.8 or newer.

## Install

```
pip install git+https://github.com/lumiocraft/lumio-winpath
```

## Use

```
lumio-winpath                 # audit user and system PATH
lumio-winpath --fix           # also print the cleaned value (changes nothing)
lumio-winpath --apply         # write the cleaned USER PATH, saving a backup first
lumio-winpath --path "C:\a;C:\b"   # analyze any PATH string
```

## What it finds

- Folders that do not exist
- The same folder listed twice, even when spelled differently (`C:\Tools\`, `c:\tools`, `%SystemRoot%\System32`)
- Variables like `%JAVA_HOME%` that are not defined
- Relative entries, quotes, and empty items
- PATH longer than 2047 characters (older tools and `setx` cut it off)
- Programs hidden by an earlier folder (`python.exe` in two places: the first one wins)

## Safety

- `--fix` only prints. `--apply` only touches the user PATH, never the machine PATH.
- `--apply` saves your old value to `path-backup-user-<time>.txt` in your home folder first.
- `%VARIABLES%` stay as variables, and the registry type stays expandable.
- Variables that are not defined are dropped, so check the printed result when you rely on a variable set later at runtime.

## Screenshots

Real output from a Windows CI runner (GitHub Actions, windows-latest):

![Audit of a real Windows PATH](docs/audit.png)

![Cleaning a PATH](docs/fix.png)

## Develop

```
pip install -e .
python -m unittest discover -s tests -v
```

The CI runs the tests on Linux and Windows.

MIT licensed. Made by Lumio.
