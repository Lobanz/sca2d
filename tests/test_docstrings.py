"""Testing simple parsing examples"""

import unittest
from sca2d import Analyser


class DocstringTestCase(unittest.TestCase):
    """Test analyser on simple scripts"""

    def setUp(self):
        """On setup a ScadParser is setup up for all unit tests"""
        self.analyser = Analyser()

    def test_module_def_docs(self):
        """Simple module definition with no args"""
        file_docstring = "/*This is the file docstring.*/"
        docstring = "/*This is the docstring.*/"
        scad = "module foo(){cube([1,2,3]);}"

        with self.subTest(1):
            success, messages = self.analyser.analyse_code(scad)
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 2, f"messages {messages}")
            # No file docstring!
            self.assertEqual(messages[0].code, "I4001")
            # No module docstring!
            self.assertEqual(messages[1].code, "I4002")

        with self.subTest(2):
            success, messages = self.analyser.analyse_code(docstring + "\n" + scad)
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 2, f"messages {messages}")
            # The file and module definition are trying to share a docstring.
            self.assertEqual(messages[0].code, "I4007")
            # No module docstring (as it was assigned to the file)!
            self.assertEqual(messages[1].code, "I4002")

        with self.subTest(3):
            success, messages = self.analyser.analyse_code(
                file_docstring + "\n\n" + docstring + "\n" + scad
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0, f"messages {messages}")

        with self.subTest(4):
            success, messages = self.analyser.analyse_code(
                "\n" + file_docstring + "\n\n" + docstring + "\n\n" + scad
            )
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 2, f"messages {messages}")
            # No spacing before the file docstring!
            self.assertEqual(messages[0].code, "I0008")
            # No spacing around the module docstring!
            self.assertEqual(messages[1].code, "I0009")

    def test_module_param_docs(self):
        """Simple module definition with no args"""

        file_docstring = "/*This is the file docstring.*/\n\n"
        a_docs = ":param a: should be called x\n"
        b_docs = ":param b: should be called y\n"
        c_docs = ":param c: should be called z\n"
        d_docs = ":param d: does not exist\n"
        docstring_intro = "/* This is the definition docstring\n\n"
        docstring_end = "*/\n"
        scad = "module foo(a,b,c){cube([a,b,c]);}"

        correct_docstring = docstring_intro + a_docs + b_docs + c_docs + docstring_end

        with self.subTest(0):
            call = file_docstring + correct_docstring + scad
            success, messages = self.analyser.analyse_code(call)
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0, f"messages {messages}")

        # All of these don't match
        docstrings = [
            # No args documented
            docstring_intro + docstring_end,
            # Not enough args documented
            docstring_intro + a_docs + docstring_end,
            docstring_intro + b_docs + docstring_end,
            docstring_intro + a_docs + b_docs + docstring_end,
            docstring_intro + a_docs + c_docs + docstring_end,
            # wrong args documented
            docstring_intro + a_docs + b_docs + d_docs + docstring_end,
            # extra args documented
            docstring_intro + a_docs + b_docs + c_docs + d_docs + docstring_end,
        ]
        for i, docstring in enumerate(docstrings):
            with self.subTest(i + 1):
                call = file_docstring + docstring + scad
                success, messages = self.analyser.analyse_code(call)
                self.assertEqual(success, 1)
                self.assertEqual(len(messages), 1, f"messages {messages}")
                self.assertEqual(messages[0].code, "I4004")

        # Duplicated instead of final!
        docstring = docstring_intro + a_docs + b_docs + b_docs + docstring_end
        with self.subTest(i + 2):
            call = file_docstring + docstring + scad
            success, messages = self.analyser.analyse_code(call)
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 2, f"messages {messages}")
            self.assertEqual(messages[0].code, "I4008")
            self.assertEqual(messages[1].code, "I4004")

        # Duplicated as well as of final!
        docstring = docstring_intro + a_docs + b_docs + b_docs + c_docs + docstring_end
        with self.subTest(i + 3):
            call = file_docstring + docstring + scad
            success, messages = self.analyser.analyse_code(call)
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 1, f"messages {messages}")
            self.assertEqual(messages[0].code, "I4008")
