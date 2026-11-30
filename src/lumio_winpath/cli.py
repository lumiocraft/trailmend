from __future__ import annotations

import argparse
import datetime as dt
import os
import sys

from . import __version__
from .core import analyze, cleaned


def read_scopes():
    """Return {'user': value, 'machine': value} on Windows (registry, unexpanded), else {'process': PATH}."""
    if os.name == "nt":
        import winreg
        out = {}
        for name, root, sub in (
            ("user", winreg.HKEY_CURRENT_USER, "Environment"),
            ("machine", winreg.HKEY_LOCAL_MACHINE,
             r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
            try:
                with winreg.OpenKey(root, sub) as k:
                    out[name] = winreg.QueryValueEx(k, "Path")[0]
            except OSError:
                out[name] = ""
        return out
    return {"process": os.environ.get("PATH", "")}


def write_user_path(value):
    import ctypes
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "Path", 0, winreg.REG_EXPAND_SZ, value)
    HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG = 0xFFFF, 0x1A, 0x2
    ctypes.windll.user32.SendMessageTimeoutW(HWND_BROADCAST, WM_SETTINGCHANGE, 0, "Environment",
                                             SMTO_ABORTIFHUNG, 5000, None)


def report_text(scope, value, windows):
    r = analyze(value, windows=windows, listdir=os.listdir)
    lines = [f"[{scope}] {len(r.entries)} entries, {r.length} characters"]
    if r.length > 2047:
        lines.append("  Too long: over 2047 characters. Some programs and setx truncate PATH here.")
    for e in r.missing:
        lines.append(f"  missing directory : {e.raw}")
    for e, first in r.duplicates:
        lines.append(f"  duplicate         : {e.raw} (same as entry {first + 1})")
    for e in r.unresolved:
        lines.append(f"  undefined variable: {e.raw}")
    for e in r.relative:
        lines.append(f"  relative path     : {e.raw}")
    for e in r.quoted:
        lines.append(f"  has quotes        : {e.raw}")
    for i in r.empty:
        lines.append(f"  empty item at position {i + 1}")
    for name, win, lose in r.shadowed[:15]:
        lines.append(f"  shadowed          : {name} in {lose} is hidden by {win}")
    if len(r.shadowed) > 15:
        lines.append(f"  ... and {len(r.shadowed) - 15} more shadowed programs")
    if len(lines) == 1:
        lines.append("  clean")
    return "\n".join(lines), r


def main(argv=None):
    p = argparse.ArgumentParser(prog="lumio-winpath",
        description="Audit and clean your PATH: missing folders, duplicates, undefined variables, hidden programs.")
    p.add_argument("--path", help="analyze this PATH string instead of the real one")
    p.add_argument("--fix", action="store_true", help="print the cleaned PATH (changes nothing)")
    p.add_argument("--apply", action="store_true",
                   help="Windows only: write the cleaned USER PATH to the registry after saving a backup")
    p.add_argument("--keep-missing", action="store_true", help="with --fix/--apply keep folders that do not exist")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)
    windows = os.name == "nt" or (a.path is not None and ";" in a.path)
    scopes = {"given": a.path} if a.path is not None else read_scopes()
    total = 0
    for scope, value in scopes.items():
        text, r = report_text(scope, value, windows)
        print(text)
        total += r.problems
        if a.fix or a.apply:
            new = cleaned(value, windows=windows, drop_missing=not a.keep_missing)
            if new != value:
                print(f"\n  cleaned {scope} PATH ({len(value)} -> {len(new)} characters):\n  {new}\n")
            if a.apply and scope == "user" and os.name == "nt":
                stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
                bk = os.path.join(os.path.expanduser("~"), f"path-backup-{scope}-{stamp}.txt")
                with open(bk, "w", encoding="utf-8") as fh:
                    fh.write(value)
                write_user_path(new)
                print(f"  Saved the old value to {bk} and updated your user PATH. Open a new terminal to see it.")
    if a.apply and os.name != "nt":
        print("--apply only works on Windows.", file=sys.stderr)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
