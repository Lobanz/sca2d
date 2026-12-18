"""Testing cli arguments and actions"""

import os
from pathlib import Path
import tempfile
import unittest
import unittest.mock

from sca2d import Analyser
from sca2d.__main__ import main


class IgnoreTestCase(unittest.TestCase):
    """Testing the ignore cli option."""

    @classmethod
    def setUpClass(cls):
        """Patch printing methods to suppress output, patch Analyser class to
        assert on calls.
        """
        cls.patchers = (
            unittest.mock.patch("sca2d.__main__.print"),
            unittest.mock.patch("sca2d.__main__.print_messages"),
            unittest.mock.patch("sca2d.__main__.Analyser", autospec=True),
        )
        mocks = tuple(patcher.start() for patcher in cls.patchers)
        cls.analyser = mocks[-1].return_value
        cls.analyser.analyse_file.return_value = (
            tuple(),
            tuple(),
        )
        cls.test_file = "tests/scadfiles/lib_foobar.scad"
        cls.test_dir = "tests/scadfiles"
        cls.test_dir_files = tuple(Path(cls.test_dir).glob("**/*.scad"))

    @classmethod
    def tearDownClass(cls):
        """Un-patch"""
        for patcher in cls.patchers:
            patcher.stop()

    def tearDown(self):
        """Reset analyse_file for each test"""
        self.analyser.analyse_file.reset_mock()

    def test_none_on_file(self):
        """Tests no ignores passed correctly for single file"""
        main((self.test_file,))
        self.analyser.analyse_file.assert_called_once_with(
            self.test_file,
            output_tree=False,
            ignore_list=[],
            library_ignore_list=[],
        )

    def test_single_on_file(self):
        """Tests single ignore is passed for single file"""
        main((self.test_file, "--ignore", "W1003"))
        self.analyser.analyse_file.assert_called_once_with(
            self.test_file,
            output_tree=False,
            ignore_list=["W1003"],
            library_ignore_list=[],
        )

    def test_multi_on_file(self):
        """Tests multiple ignores split and passed for single file"""
        main((self.test_file, "--ignore", "W1003,E2004"))
        self.analyser.analyse_file.assert_called_once_with(
            self.test_file,
            output_tree=False,
            ignore_list=["E2004", "W1003"],
            library_ignore_list=[],
        )

    def test_library_ignore_on_file(self):
        """Tests library ignores are split and passed for single file"""
        main((self.test_file, "--library-ignore", "W3004,W3002"))
        self.analyser.analyse_file.assert_called_once_with(
            self.test_file,
            output_tree=False,
            ignore_list=[],
            library_ignore_list=["W3002", "W3004"],
        )

    def test_passed_for_dir(self):
        """Tests that ignore is passed for a directory"""
        self.assertGreater(len(self.test_dir_files), 0)
        main((self.test_dir, "--ignore", "W1003,E2004"))
        self.assertEqual(
            len(self.test_dir_files), self.analyser.analyse_file.call_count
        )
        for call_args in self.analyser.analyse_file.call_args_list:
            self.assertEqual(call_args.kwargs["ignore_list"], ["E2004", "W1003"])

    def test_multiple_paths(self):
        """Tests every file and directory given is analysed, with the ignore list"""
        main((self.test_file, self.test_dir, "--ignore", "W1003"))
        analysed = [
            call_args.args[0] for call_args in self.analyser.analyse_file.call_args_list
        ]
        self.assertEqual(len(analysed), 1 + len(self.test_dir_files))
        self.assertEqual(analysed[0], self.test_file)
        for call_args in self.analyser.analyse_file.call_args_list:
            self.assertEqual(call_args.kwargs["ignore_list"], ["W1003"])

    def test_missing_path_exits_before_analysis(self):
        """Tests a missing path is reported and nothing is analysed"""
        with self.assertRaises(SystemExit):
            main((self.test_file, "tests/scadfiles/no_such_file.scad"))
        self.analyser.analyse_file.assert_not_called()

    def test_exception_on_unknown_messageid(self):
        """Show an exception is raised when an unknown messageid is passed"""
        with self.assertRaises(AssertionError):
            main((self.test_file, "--ignore", "W1003,E5000"))


class SharedParseTestCase(unittest.TestCase):
    """Testing that one run over several files parses a shared library once."""

    def test_shared_library_parsed_once(self):
        """Two files using the same library: the library is parsed once"""
        parsed = []
        real_parse_file = Analyser._parse_file

        def counting_parse_file(analyser, filename):
            parsed.append(os.path.realpath(filename))
            return real_parse_file(analyser, filename)

        with tempfile.TemporaryDirectory() as tmp:
            lib = os.path.join(tmp, "shared_lib.scad")
            with open(lib, "w") as lib_file:
                lib_file.write("function shared_lib_one() = 1;\n")
            users = []
            for name in ("user_a.scad", "user_b.scad"):
                users.append(os.path.join(tmp, name))
                with open(users[-1], "w") as user_file:
                    user_file.write("use <shared_lib.scad>\necho(shared_lib_one());\n")
            with (
                unittest.mock.patch.object(
                    Analyser, "_parse_file", counting_parse_file
                ),
                unittest.mock.patch("sca2d.__main__.print"),
                unittest.mock.patch("sca2d.__main__.print_messages"),
            ):
                main(tuple(users))
        self.assertEqual(parsed.count(os.path.realpath(lib)), 1)
        self.assertEqual(len(parsed), 3)


class FailOnWarningsTestCase(unittest.TestCase):
    """The exit status with and without --fail-on-warnings"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.warning_file = os.path.join(self._tmp.name, "warning.scad")
        with open(self.warning_file, "w", encoding="utf-8") as scad_file:
            # Parameter `b` is never used: W2007, a warning and nothing worse.
            scad_file.write(
                "// A file with one warning.\nmodule m(a, b) cube(a);\nm(1, 2);\n"
            )
        self.clean_file = os.path.join(self._tmp.name, "clean.scad")
        with open(self.clean_file, "w", encoding="utf-8") as scad_file:
            scad_file.write(
                "// A file with no warnings.\nmodule m(a) cube(a);\nm(1);\n"
            )

    def tearDown(self):
        self._tmp.cleanup()

    def _exit_status(self, *cli_arguments):
        with unittest.mock.patch("sys.stdout"):
            try:
                main(cli_arguments)
            except SystemExit as exit_info:
                return exit_info.code
        return 0

    def test_warning_passes_without_option(self):
        """Check a warning alone does not fail the run by default"""
        self.assertEqual(self._exit_status(self.warning_file), 0)

    def test_warning_fails_with_option(self):
        """Check a warning fails the run with --fail-on-warnings"""
        self.assertEqual(self._exit_status("--fail-on-warnings", self.warning_file), 1)

    def test_ignored_warning_does_not_fail(self):
        """Check an ignored warning does not count"""
        self.assertEqual(
            self._exit_status(
                "--fail-on-warnings", "--ignore=W2007", self.warning_file
            ),
            0,
        )

    def test_clean_file_passes_with_option(self):
        """Check info messages alone do not fail the run"""
        self.assertEqual(self._exit_status("--fail-on-warnings", self.clean_file), 0)
