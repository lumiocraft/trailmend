from __future__ import annotations

import argparse
import datetime as dt
import os
import sys

from . import __version__
from .core import analyze, plan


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


def report_text(scope, value, windows, drives=True):
    r = analyze(value, windows=windows, listdir=os.listdir, drives=drives)
    total = len(r.entries) + len(r.empty)
    lines = [f"[{scope}] {total} entries, {r.length} characters"]
    if windows and not drives:
        lines.append("  drive checks skipped (not running on Windows)")
    if r.length > 2047:
        lines.append("  Too long: over 2047 characters. Some programs and setx truncate PATH here.")
    for e in r.missing:
        lines.append(f"  missing directory : {e.raw}")
    for e in r.unavailable:
        lines.append(f"  drive not ready   : {e.raw} (kept unless you ask to drop it)")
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


def plan_text(scope, value, pl, total_entries):
    """Show exactly what would go, so nothing is removed that the user did not see."""
    kept = total_entries - len(pl.removed)
    lines = [f"\n  cleaning {scope}: remove {len(pl.removed)} of {total_entries} entries, keep {kept}"]
    for raw, reason in pl.removed[:20]:
        lines.append(f"    - {raw or '(empty)'}  [{reason}]")
    if len(pl.removed) > 20:
        lines.append(f"    ... and {len(pl.removed) - 20} more")
    if pl.kept_unavailable:
        lines.append(f"  kept {len(pl.kept_unavailable)} entr"
                     f"{'y' if len(pl.kept_unavailable) == 1 else 'ies'} on a drive or share that is not"
                     f" reachable right now (add --drop-unavailable to remove them)")
    lines.append(f"  cleaned {scope} PATH ({len(value)} -> {len(pl.value)} characters):\n  {pl.value}\n")
    return "\n".join(lines)


def ask(prompt):
    try:
        return input(prompt).strip().lower() == "yes"
    except EOFError:
        return False


def main(argv=None):
    p = argparse.ArgumentParser(prog="trailmend",
        description="Audit and clean your PATH: missing folders, duplicates, undefined variables, hidden programs.")
    p.add_argument("--path", help="analyze this PATH string instead of the real one")
    p.add_argument("--fix", action="store_true", help="print the cleaned PATH and what would be removed (changes nothing)")
    p.add_argument("--apply", action="store_true",
                   help="Windows only: write the cleaned USER PATH to the registry after a backup and a confirmation")
    p.add_argument("--keep-missing", action="store_true", help="with --fix/--apply keep folders that do not exist")
    p.add_argument("--drop-unavailable", action="store_true",
                   help="with --fix/--apply also remove entries on a drive or network share that is not reachable now")
    p.add_argument("--yes", action="store_true", help="with --apply do not ask for confirmation")
    p.add_argument("--force", action="store_true",
                   help="with --apply allow a result that empties PATH or removes most of it")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)
    windows = os.name == "nt" or (a.path is not None and ";" in a.path)
    drives = os.name == "nt"
    scopes = {"given": a.path} if a.path is not None else read_scopes()
    total = 0
    for scope, value in scopes.items():
        text, r = report_text(scope, value, windows, drives)
        print(text)
        total += r.problems
        if not (a.fix or a.apply):
            continue
        if a.apply and os.name == "nt" and scope == "machine":
            print(f"\n  {scope} PATH is reported only. --apply never writes it (it needs admin rights);"
                  f" use --fix to preview a cleaned {scope} PATH.")
            continue
        sep = ";" if windows else ":"
        entries = value.split(sep)
        pl = plan(value, windows=windows, drives=drives, drop_missing=not a.keep_missing,
                  drop_unavailable=a.drop_unavailable)
        if pl.value == value:
            print("\n  nothing to clean: the PATH is already as short as these rules allow")
            continue
        print(plan_text(scope, value, pl, len(entries)))
        removing_all = not pl.value.strip()
        removing_most = len(pl.removed) >= 3 and len(pl.removed) * 2 >= max(len(entries), 1)
        if a.apply and removing_all and not a.force:
            print("  Refusing to write: the cleaned PATH would be empty, which breaks every command.\n"
                  "  Nothing was written to this PATH. Re-run with --keep-missing, or with --force if you really mean it.",
                  file=sys.stderr)
            return 2
        if a.apply and removing_most and not a.force:
            print(f"  Refusing to write: this removes {len(pl.removed)} of {len(entries)} entries."
                  f" If a drive is unplugged or a network share is offline, connect it and re-run first.\n"
                  f"  Nothing was written to this PATH. Re-run with --force to go ahead.", file=sys.stderr)
            return 2
        if a.apply and scope == "user" and os.name == "nt":
            if not a.yes:
                print("  About to write your USER PATH. A backup of the old value is saved first.")
                if not ask("  Type yes to continue: "):
                    print("  Cancelled. Nothing was written.")
                    return 1
            stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            bk = os.path.join(os.path.expanduser("~"), f"path-backup-{scope}-{stamp}.txt")
            with open(bk, "w", encoding="utf-8") as fh:
                fh.write(value)
            write_user_path(pl.value)
            print(f"  Saved the old value to {bk} and updated your user PATH. Open a new terminal to see it.")
            print(f"  To undo, open {bk} and paste its contents back into the PATH editor.")
    if a.apply and os.name != "nt":
        print("--apply only works on Windows. Use --fix to see the result without writing anything.",
              file=sys.stderr)
        return 2
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
