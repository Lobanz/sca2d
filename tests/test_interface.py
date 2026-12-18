"""Testing interface stubs: OpenSCAD files holding only a file's interface"""

import os
import shutil
import tempfile
import unittest

from sca2d.sca2d import Analyser, ScadParser
from sca2d.outerscope import OuterScope
from sca2d import interface

SCAD_DIR = os.path.join(os.path.dirname(__file__), "scadfiles", "interface")


def _interface_view(scope):
    """Everything about a parsed file that another file's analysis reads."""

    def params(definition):
        return [
            (arg.name, arg.is_kwarg, arg.default if arg.is_kwarg else None)
            for arg in definition.arg_definition
        ]

    return {
        "uses": [statement.filename for statement in scope.used_files],
        "includes": [statement.filename for statement in scope.included_files],
        "vars": [var.name for var in scope.assigned_vars],
        "modules": [(mod.name, params(mod)) for mod in scope.defined_modules],
        "functions": [(func.name, params(func)) for func in scope.defined_functions],
    }


class InterfaceStubTestCase(unittest.TestCase):
    """Making, parsing and checking stubs"""

    def setUp(self):
        self.parser = ScadParser()
        self.filename = os.path.join(SCAD_DIR, "lib_full.scad")
        with open(self.filename, encoding="utf-8") as file_obj:
            self.code = file_obj.read()
        self.scope = OuterScope(self.parser.parse(self.code), self.code, self.filename)

    def test_stub_text(self):
        """Check a stub keeps signatures and default text, and drops bodies"""
        stub = interface.make_stub(self.scope)
        # Uses are written before includes: SCA2D gathers each as a group.
        expected = [
            "use <lib_use.scad>",
            "include <lib_inc.scad>",
            "size = undef;",
            "half = undef;",
            'module box(dims = size, center = false, label = "a;b") {}',
            "module ring(r, h = 1, pts = [for (i = [0:2]) i], twist = -1) {}",
            "function area(d = [1, 2]) = undef;",
            "function scaler(k = 2) = undef;",
        ]
        self.assertEqual(stub.split("\n")[1:], expected + [""])

    def test_stub_has_same_interface(self):
        """Check the parsed stub presents the same interface as the original"""
        stub = interface.make_stub(self.scope)
        stub_scope = OuterScope(self.parser.parse(stub), stub, self.filename)
        self.assertEqual(_interface_view(stub_scope), _interface_view(self.scope))

    def test_header(self):
        """Check a stub's header identifies exactly the content it describes"""
        stub = interface.make_stub(self.scope)
        header = interface.read_header(stub)
        self.assertEqual(header["source"], os.path.abspath(self.filename))
        self.assertEqual(header["format"], str(interface.STUB_FORMAT))
        self.assertTrue(interface.is_current(stub, self.code))
        self.assertFalse(interface.is_current(stub, self.code + "\n"))
        self.assertIsNone(interface.read_header(self.code))
        self.assertFalse(interface.is_current(self.code, self.code))


class InterfaceCacheTestCase(unittest.TestCase):
    """Analysis with the interface cache gives the same findings as without it"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        # A copy of the fixtures, so a test can edit a library.
        self.scad_dir = os.path.join(self._tmp.name, "scad")
        shutil.copytree(SCAD_DIR, self.scad_dir)
        self.cache_dir = os.path.join(self._tmp.name, "cache")

    def tearDown(self):
        self._tmp.cleanup()

    def _findings(self, name, cache_dir=None):
        analyser = Analyser(interface_cache_dir=cache_dir)
        success, messages = analyser.analyse_file(
            os.path.join(self.scad_dir, name), ignore_list=["I4001", "I4002"]
        )
        self.assertTrue(success)
        return [str(message) for message in messages]

    def _codes(self, findings):
        return sorted(finding.split(": ")[1] for finding in findings)

    def test_same_findings_cold_and_warm(self):
        """Check an empty and a filled cache both give the findings of a full parse"""
        plain = self._findings("caller.scad")
        self.assertEqual(
            self._codes(plain), ["E2002", "W1002", "W3001", "W3001", "W3002"]
        )
        self.assertEqual(self._findings("caller.scad", self.cache_dir), plain)
        self.assertEqual(self._findings("caller.scad", self.cache_dir), plain)

    def test_changed_library_not_served_stale(self):
        """Check a library edited after caching is read as it is now"""
        # Until the edit nothing from lib_full.scad is used, so it is also not needed.
        self.assertEqual(
            self._codes(self._findings("caller_new.scad", self.cache_dir)),
            ["E2002", "W1002"],
        )
        with open(os.path.join(self.scad_dir, "lib_full.scad"), "a") as lib:
            lib.write("module added_later() {}\n")
        self.assertEqual(self._findings("caller_new.scad", self.cache_dir), [])

    def test_valid_cached_stub_is_used(self):
        """Check a cached stub whose header matches is what analysis reads"""
        self._findings("caller.scad", self.cache_dir)
        changed = 0
        for name in os.listdir(self.cache_dir):
            path = os.path.join(self.cache_dir, name)
            with open(path, encoding="utf-8") as stub_file:
                stub = stub_file.read()
            if "module box(" in stub:
                with open(path, "w", encoding="utf-8") as stub_file:
                    stub_file.write(stub.replace("module box(", "module renamed_box("))
                changed += 1
        self.assertEqual(changed, 1)
        findings = self._findings("caller.scad", self.cache_dir)
        self.assertIn(
            "E2002: Module `box` used but never defined.", "\n".join(findings)
        )

    def test_named_file_analysed_in_full(self):
        """Check a file named for analysis is analysed in full after being cached"""
        analyser = Analyser(interface_cache_dir=self.cache_dir)
        lib_inc = os.path.join(self.scad_dir, "lib_inc.scad")
        analyser.analyse_file(os.path.join(self.scad_dir, "caller.scad"))
        _, messages = analyser.analyse_file(lib_inc)
        _, plain_messages = Analyser().analyse_file(lib_inc)
        self.assertEqual(
            [str(message) for message in messages],
            [str(message) for message in plain_messages],
        )
        # The undefined variable is in a module body, which a stub does not keep.
        self.assertIn("E2001", [message.code for message in messages])

    def test_syntax_error_same_and_not_cached(self):
        """Check a used file with a syntax error is reported as before, and not cached"""
        plain = self._findings("caller_broken.scad")
        self.assertEqual(self._codes(plain), ["E3001", "W1002"])
        self.assertEqual(self._findings("caller_broken.scad", self.cache_dir), plain)
        self.assertFalse(os.path.exists(self.cache_dir))

    def test_unwritable_cache_still_analyses(self):
        """Check analysis is unchanged when the cache folder cannot be created"""
        blocker = os.path.join(self._tmp.name, "not_a_folder")
        with open(blocker, "w") as blocker_file:
            blocker_file.write("")
        cache_dir = os.path.join(blocker, "cache")
        self.assertEqual(
            self._findings("caller.scad", cache_dir), self._findings("caller.scad")
        )
