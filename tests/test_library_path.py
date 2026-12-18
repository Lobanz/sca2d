"""Testing that use/include statements resolve to the same file OpenSCAD loads"""

import os
import tempfile
import unittest
import unittest.mock

from sca2d import utilities


class _Statement:
    """The two attributes of a UseIncStatement that locate_file reads."""

    def __init__(self, filename, calling_file):
        self.filename = filename
        self.calling_file = calling_file


class LibraryPathOrderTestCase(unittest.TestCase):
    """OpenSCAD searches the calling file's folder, then OPENSCADPATH, then the
    user and system library folders. The first match wins."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = self._tmp.name
        self.project = os.path.join(root, "project")
        self.openscadpath_dir = os.path.join(root, "openscadpath")
        self.user_library = os.path.join(root, "user_library")
        for lib_dir in (self.openscadpath_dir, self.user_library):
            os.makedirs(os.path.join(lib_dir, "ordlib"))
            with open(os.path.join(lib_dir, "ordlib", "where.scad"), "w") as file_obj:
                file_obj.write("function ord_where() = 1;\n")
        os.makedirs(self.project)
        self.statement = _Statement(
            "ordlib/where.scad", os.path.join(self.project, "part.scad")
        )

    def tearDown(self):
        self._tmp.cleanup()

    def _locate(self, openscadpath):
        env = {"OPENSCADPATH": openscadpath}
        with (
            unittest.mock.patch.dict(os.environ, env),
            unittest.mock.patch.object(
                utilities, "library_path", return_value=[self.user_library]
            ),
        ):
            return utilities.locate_file(self.statement)

    def test_openscadpath_before_user_library(self):
        """A file on OPENSCADPATH wins over the same file in the user library"""
        located = self._locate(self.openscadpath_dir)
        self.assertEqual(
            located, os.path.join(self.openscadpath_dir, "ordlib", "where.scad")
        )

    def test_user_library_when_not_on_openscadpath(self):
        """Without an OPENSCADPATH match the user library is used"""
        located = self._locate(os.path.join(self._tmp.name, "empty"))
        self.assertEqual(
            located, os.path.join(self.user_library, "ordlib", "where.scad")
        )

    def test_empty_openscadpath_entry_ignored(self):
        """An empty OPENSCADPATH entry does not resolve against the current directory"""
        with unittest.mock.patch.dict(os.environ, {"OPENSCADPATH": ""}):
            self.assertEqual(utilities.openscadpath(), [])
        sep = os.pathsep
        with unittest.mock.patch.dict(
            os.environ, {"OPENSCADPATH": f"{sep}{self.openscadpath_dir}{sep}"}
        ):
            self.assertEqual(utilities.openscadpath(), [self.openscadpath_dir])
