"""Testing --library-ignore: call checks dropped only for calls into library files"""

import os
import tempfile
import unittest
import unittest.mock

from sca2d import Analyser, utilities
from sca2d.__main__ import parse_args


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file_obj:
        file_obj.write(text)


class LibraryIgnoreTestCase(unittest.TestCase):
    """A project calling a library on OPENSCADPATH and a module of its own"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = self._tmp.name
        self.lib_dir = os.path.join(root, "libraries")
        self.project = os.path.join(root, "project")
        # The library's entry file includes a sibling by relative path, as
        # BOSL2's std.scad does: both are library files.
        _write(
            os.path.join(self.lib_dir, "mylib", "std.scad"),
            "include <inner.scad>\nmodule libmod(a, b) cube(a + b);\n",
        )
        _write(
            os.path.join(self.lib_dir, "mylib", "inner.scad"),
            "module innermod(a, b) cube(a + b);\n",
        )
        _write(
            os.path.join(self.project, "local.scad"),
            "module localmod(a, b) cube(a + b);\n",
        )
        self.caller = os.path.join(self.project, "caller.scad")
        _write(
            self.caller,
            "include <mylib/std.scad>\n"
            "use <local.scad>\n"
            "libmod(1);\n"  # line 3: W3002
            "innermod(1);\n"  # line 4: W3002
            "localmod(1);\n"  # line 5: W3002
            "libmod(1, bb = 2);\n",  # line 6: W3003 and W3004
        )

    def tearDown(self):
        self._tmp.cleanup()

    def _findings(self, library_ignore_list=None, openscadpath=None):
        if openscadpath is None:
            openscadpath = self.lib_dir
        with (
            unittest.mock.patch.dict(os.environ, {"OPENSCADPATH": openscadpath}),
            unittest.mock.patch.object(utilities, "library_path", return_value=[]),
        ):
            _, messages = Analyser().analyse_file(
                self.caller,
                ignore_list=["I4001", "I4002"],
                library_ignore_list=library_ignore_list,
            )
        return sorted((m.line, m.code) for m in messages)

    def test_without_option_everything_reported(self):
        """Check nothing is dropped without the option"""
        self.assertEqual(
            self._findings(),
            [(3, "W3002"), (4, "W3002"), (5, "W3002"), (6, "W3003"), (6, "W3004")],
        )

    def test_library_calls_dropped_own_calls_kept(self):
        """Check listed codes are dropped for library calls only"""
        # Line 5 calls the project's own module, so its W3002 stays. The
        # misspelled keyword on line 6 is not listed, so it stays too.
        self.assertEqual(
            self._findings(["W3002", "W3004"]), [(5, "W3002"), (6, "W3003")]
        )

    def test_empty_openscadpath_entry_is_not_the_project(self):
        """Check an empty OPENSCADPATH entry does not make project files library files"""
        openscadpath = os.pathsep + self.lib_dir + os.pathsep
        cwd = os.getcwd()
        os.chdir(self.project)
        try:
            findings = self._findings(["W3002", "W3004"], openscadpath=openscadpath)
        finally:
            os.chdir(cwd)
        self.assertIn((5, "W3002"), findings)

    def test_only_call_check_codes_accepted(self):
        """Check the option refuses codes that are not call checks"""
        args = parse_args(["--library-ignore=W3002,W3004", "x.scad"])
        self.assertEqual(args.library_ignore, ["W3002", "W3004"])
        with unittest.mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            parse_args(["--library-ignore=E2001", "x.scad"])
