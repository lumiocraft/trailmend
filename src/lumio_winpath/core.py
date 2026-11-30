"""PATH analysis. Pure functions so they can be tested on any OS."""
from __future__ import annotations

import ntpath
import os
import posixpath
import re
from dataclasses import dataclass, field

PATHEXT_DEFAULT = (".COM", ".EXE", ".BAT", ".CMD", ".PS1")
VAR = re.compile(r"%([^%]+)%")


@dataclass
class Entry:
    raw: str
    expanded: str
    index: int


@dataclass
class Report:
    entries: list = field(default_factory=list)
    missing: list = field(default_factory=list)       # directory does not exist
    duplicates: list = field(default_factory=list)    # (entry, first_index)
    empty: list = field(default_factory=list)         # blank items
    quoted: list = field(default_factory=list)        # wrapped in quotes
    relative: list = field(default_factory=list)      # not absolute
    unresolved: list = field(default_factory=list)    # %VAR% with no value
    shadowed: list = field(default_factory=list)      # (name, winner_dir, loser_dir)
    length: int = 0

    @property
    def problems(self):
        return (len(self.missing) + len(self.duplicates) + len(self.empty) + len(self.quoted)
                + len(self.relative) + len(self.unresolved))


def split_path(value, sep=";"):
    return value.split(sep) if value else []


def expand(raw, env):
    """Expand %VAR% using env (case-insensitive). Unknown variables are left as-is."""
    low = {k.lower(): v for k, v in env.items()}
    return VAR.sub(lambda m: low.get(m.group(1).lower(), m.group(0)), raw)


def normalize(p, windows=True):
    p = p.strip().strip('"')
    if windows:
        p = ntpath.normpath(p) if p else p
        return p.rstrip("\\").lower() if len(p) > 3 else p.lower()
    return posixpath.normpath(p) if p else p


def analyze(value, env=None, windows=True, exists=os.path.isdir, listdir=None, pathext=PATHEXT_DEFAULT):
    env = env if env is not None else dict(os.environ)
    sep = ";" if windows else ":"
    r = Report(length=len(value))
    seen = {}
    for i, raw in enumerate(split_path(value, sep)):
        if raw.strip() == "":
            r.empty.append(i)
            continue
        e = Entry(raw, expand(raw.strip(), env), i)
        r.entries.append(e)
        if raw.strip().startswith('"') and raw.strip().endswith('"'):
            r.quoted.append(e)
        if VAR.search(e.expanded):
            r.unresolved.append(e)
            continue
        key = normalize(e.expanded, windows)
        isabs = ntpath.isabs(key) if windows else posixpath.isabs(key)
        if not isabs:
            r.relative.append(e)
        if key in seen:
            r.duplicates.append((e, seen[key]))
        else:
            seen[key] = i
        if not exists(key.strip('"') if not windows else e.expanded.strip().strip('"')):
            r.missing.append(e)
    if listdir:
        winners = {}
        for key, i in sorted(seen.items(), key=lambda kv: kv[1]):
            entry = next(x for x in r.entries if x.index == i)
            try:
                names = listdir(entry.expanded.strip().strip('"'))
            except OSError:
                continue
            for n in names:
                base, ext = os.path.splitext(n)
                if ext.upper() in pathext:
                    k = base.lower()
                    if k in winners and winners[k][1] != entry.expanded:
                        r.shadowed.append((base, winners[k][1], entry.expanded))
                    else:
                        winners.setdefault(k, (base, entry.expanded))
    return r


def cleaned(value, env=None, windows=True, exists=os.path.isdir, drop_missing=True):
    """Return PATH without blanks, duplicates and (optionally) missing dirs. Keeps order and %VARS%."""
    env = env if env is not None else dict(os.environ)
    sep = ";" if windows else ":"
    out, seen = [], set()
    for raw in split_path(value, sep):
        s = raw.strip()
        if not s:
            continue
        s = s.strip('"') if s.startswith('"') and s.endswith('"') else s
        ex = expand(s, env)
        if VAR.search(ex):
            continue
        key = normalize(ex, windows)
        if key in seen:
            continue
        if drop_missing and not exists(ex):
            continue
        seen.add(key)
        out.append(s)
    return sep.join(out)
