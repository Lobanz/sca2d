"""Testing simple parsing examples"""

import os
import unittest
from sca2d import Analyser

DOCS_IGNORE_LIST = ["I4001", "I4002", "I4003"]


class FileAnalysisTestCase(unittest.TestCase):
    """Testing the analyser on actual scad files"""

    def setUp(self):
        """On setup a ScadParser is setup up for all unit tests"""
        self.analyser = Analyser()
        self.scadfile_path = os.path.join("tests", "scadfiles")

    def test_use_import_global(self):
        """Check that a file with no scad code warns"""
        filename = os.path.join(self.scadfile_path, "test_use_import_global.scad")
        success, messages = self.analyser.analyse_file(
            filename, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "E2001")

    def test_include_import_global(self):
        """Check that a file with no scad code warns"""
        filename = os.path.join(self.scadfile_path, "test_include_import_global.scad")
        success, messages = self.analyser.analyse_file(
            filename, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)

    def test_use_unneeded(self):
        """Check that a file with no scad code warns"""
        filename = os.path.join(self.scadfile_path, "test_use_unneeded.scad")
        success, messages = self.analyser.analyse_file(
            filename, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "W1001")

    def test_redefined_builtin_is_not_a_duplicate_import(self):
        """Check a library redefining a builtin module is not reported as a duplicate"""
        filename = os.path.join(self.scadfile_path, "test_redefine_builtin.scad")
        success, messages = self.analyser.analyse_file(
            filename, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual([m.code for m in messages], [])

    def test_include_setting_special_vars_is_needed(self):
        """Check an include that sets top-level special variables is never unneeded"""
        filename = os.path.join(
            self.scadfile_path, "test_include_for_special_vars.scad"
        )
        success, messages = self.analyser.analyse_file(
            filename, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual([m.code for m in messages], [])

    def test_duplicate_import(self):
        """Check two imports defining the same module are reported"""
        filename = os.path.join(self.scadfile_path, "test_duplicate_import.scad")
        success, messages = self.analyser.analyse_file(
            filename, ignore_list=DOCS_IGNORE_LIST
        )
        self.assertEqual(success, 1)
        self.assertEqual([m.code for m in messages], ["W2011"])

    def test_docs(self):
        """Check that a file with no scad code warns"""
        filename = os.path.join(self.scadfile_path, "test_docs.scad")
        success, messages = self.analyser.analyse_file(filename)
        self.assertEqual(success, 1)
        self.assertEqual(messages[0].code, "I4002")
        self.assertIn("foo", messages[0].message)
        self.assertEqual(messages[1].code, "W2007")
        self.assertEqual(len(messages), 2)
