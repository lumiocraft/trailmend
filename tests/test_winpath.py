import contextlib
import io
import unittest
from lumio_winpath.core import analyze, cleaned, expand, normalize, plan

EXISTING = {"c:", r"c:\windows", r"c:\windows\system32", r"c:\tools", r"c:\users\me\bin"}
def ex(p):
    return p.strip('"').rstrip("\\").lower() in EXISTING

ENV = {"SystemRoot": r"C:\Windows", "USERPROFILE": r"C:\Users\me"}

class T(unittest.TestCase):
    def test_expand(self):
        self.assertEqual(expand(r"%systemroot%\system32", ENV), r"C:\Windows\system32")
        self.assertEqual(expand(r"%NOPE%\x", ENV), r"%NOPE%\x")

    def test_normalize(self):
        self.assertEqual(normalize('"C:\\Tools\\"'), r"c:\tools")
        self.assertEqual(normalize(r"C:\a\..\Tools"), r"c:\tools")

    def test_report(self):
        v = r"C:\Windows;C:\Tools\;c:\tools;C:\Gone;;%SystemRoot%\system32;%NOPE%\bin;bin;" + '"C:\\Users\\me\\bin"'
        r = analyze(v, ENV, True, exists=ex)
        self.assertEqual([e.raw for e in r.missing], ["C:\\Gone", "bin"])
        self.assertEqual(len(r.duplicates), 1)
        self.assertEqual(r.duplicates[0][1], 1)
        self.assertEqual(len(r.empty), 1)
        self.assertEqual([e.raw for e in r.unresolved], [r"%NOPE%\bin"])
        self.assertEqual([e.raw for e in r.relative], ["bin"])
        self.assertEqual(len(r.quoted), 1)

    def test_duplicate_via_variable(self):
        r = analyze(r"C:\Windows\system32;%SystemRoot%\System32", ENV, True, exists=ex)
        self.assertEqual(len(r.duplicates), 1)

    def test_clean(self):
        v = r"C:\Windows;C:\Tools\;c:\tools;C:\Gone;;%SystemRoot%\system32;%NOPE%\bin"
        out = cleaned(v, ENV, True, exists=lambda p: ex(expand(p, ENV)))
        self.assertEqual(out, r"C:\Windows;C:\Tools\;%SystemRoot%\system32")
        keep = cleaned(v, ENV, True, exists=ex, drop_missing=False)
        self.assertIn(r"C:\Gone", keep)

    def test_shadowed(self):
        listing = {r"c:\windows": ["python.exe"], r"c:\tools": ["python.exe", "git.exe"]}
        r = analyze(r"C:\Windows;C:\Tools", ENV, True, exists=ex, listdir=lambda p: listing[p.lower()])
        self.assertEqual(len(r.shadowed), 1)
        self.assertEqual(r.shadowed[0][0], "python")

    def test_length(self):
        self.assertEqual(analyze(r"C:\Windows;C:\Tools", ENV, True, exists=ex).length, 19)

    def test_posix(self):
        r = analyze("/usr/bin:/bin:/nope", {}, False, exists=lambda p: p in ("/usr/bin", "/bin"))
        self.assertEqual([e.raw for e in r.missing], ["/nope"])

    # --- data-loss guardrails -------------------------------------------------

    def test_drive_not_ready_is_kept(self):
        v = r"C:\Windows;D:\Tools\bin"
        out = cleaned(v, ENV, True, exists=ex)
        self.assertIn(r"D:\Tools\bin", out, "an unplugged drive must not be cleaned away")
        out2 = cleaned(v, ENV, True, exists=ex, drop_unavailable=True)
        self.assertNotIn(r"D:\Tools\bin", out2)

    def test_network_share_is_kept(self):
        v = r"C:\Windows;\\server\share\bin"
        out = cleaned(v, ENV, True, exists=ex)
        self.assertIn(r"\\server\share\bin", out)
        self.assertNotIn(r"\\server\share\bin", cleaned(v, ENV, True, exists=ex, drop_unavailable=True))

    def test_report_separates_unavailable_from_missing(self):
        r = analyze(r"C:\Windows;D:\Tools;\\nas\pub\bin;C:\Gone", ENV, True, exists=ex)
        self.assertEqual([e.raw for e in r.unavailable], [r"D:\Tools", r"\\nas\pub\bin"])
        self.assertEqual([e.raw for e in r.missing], [r"C:\Gone"])

    def test_plan_explains_every_removal(self):
        v = r"C:\Windows;C:\Windows;C:\Gone;;%NOPE%\bin"
        pl = plan(v, ENV, True, exists=ex)
        reasons = [reason for _, reason in pl.removed]
        self.assertIn("duplicate", reasons)
        self.assertIn("folder does not exist", reasons)
        self.assertIn("undefined variable", reasons)
        self.assertIn("empty item", reasons)

    def test_apply_refuses_to_empty_path(self):
        # undefined variables are always dropped, so this cleans to nothing on every platform
        from lumio_winpath.cli import main
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(["--path", r"%NOPE_A%\bin;%NOPE_B%\bin", "--apply", "--yes"])
        self.assertEqual(rc, 2)
        self.assertIn("Refusing to write", err.getvalue())

    def test_apply_refuses_to_remove_most_of_the_path(self):
        from lumio_winpath.cli import main
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(["--path", r"C:\Windows;C:\Gone;D:\Gone;E:\Gone", "--apply", "--yes", "--drop-unavailable"])
        self.assertEqual(rc, 2)
        self.assertIn("Refusing to write", err.getvalue())

    def _apply_with_fake_registry(self, user, machine, extra=()):
        """Run --apply against a fake registry. Never touches the real PATH or the real home folder."""
        import os
        import tempfile
        from unittest import mock
        from lumio_winpath import cli
        written = []
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as home, \
                mock.patch.object(os, "name", "nt"), \
                mock.patch.object(os.path, "expanduser", lambda p: home), \
                mock.patch.object(cli, "read_scopes", lambda: {"user": user, "machine": machine}), \
                mock.patch.object(cli, "write_user_path", lambda v: written.append(v)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["--apply", "--yes", "--keep-missing", *extra])
        return rc, written, out.getvalue(), err.getvalue()

    def test_apply_writes_user_scope_even_if_machine_scope_would_be_refused(self):
        # Regression: the machine scope used to be planned too, so a user write could succeed
        # and then the run printed "Nothing was written" and exited 2.
        rc, written, out, err = self._apply_with_fake_registry(
            r"C:\Tools;C:\Tools;C:\Users\me\bin", r"%NOPE_A%\bin;%NOPE_B%\bin")
        self.assertEqual(written, [r"C:\Tools;C:\Users\me\bin"])
        self.assertNotIn("Refusing", err)
        self.assertNotIn("Nothing was written", out + err)
        self.assertIn("never writes it", out)

    def test_apply_never_writes_machine_scope(self):
        rc, written, out, err = self._apply_with_fake_registry(
            r"C:\Tools", r"C:\Windows;C:\Windows;%NOPE%\x")
        self.assertEqual(written, [])
        self.assertIn("machine PATH is reported only", out)

    def test_apply_refusal_on_user_scope_writes_nothing(self):
        rc, written, out, err = self._apply_with_fake_registry(r"%NOPE_A%\bin;%NOPE_B%\bin", r"C:\Windows")
        self.assertEqual(rc, 2)
        self.assertEqual(written, [])
        self.assertIn("Nothing was written", err)


if __name__ == "__main__":
    unittest.main()
