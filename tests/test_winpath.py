import unittest
from lumio_winpath.core import analyze, cleaned, expand, normalize

DIRS = {r"c:\windows", r"c:\windows\system32", r"c:\tools", r"c:\users\me\bin"}
def ex(p):
    return p.strip('"').rstrip("\\").lower() in DIRS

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
        fake = {r"C:\A": ["python.exe", "a.txt"], r"C:\B": ["Python.EXE", "tool.cmd"]}
        r = analyze(r"C:\A;C:\B", {}, True, exists=lambda p: True, listdir=lambda d: fake[d])
        self.assertEqual(r.shadowed, [("Python", r"C:\A", r"C:\B")])

    def test_length(self):
        r = analyze(";".join([r"C:\Windows"] * 300), {}, True, exists=ex)
        self.assertGreater(r.length, 2047)

    def test_posix(self):
        r = analyze("/usr/bin:/usr/bin:/nope", {}, False, exists=lambda p: p == "/usr/bin")
        self.assertEqual(len(r.duplicates), 1); self.assertEqual(len(r.missing), 1)

if __name__ == "__main__":
    unittest.main()
