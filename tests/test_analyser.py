'''Testing simple parsing examples'''

import unittest
from sca2d import Analyser


class AnalyserTestCase(unittest.TestCase):
    '''Test analyser on simple scripts'''

    def setUp(self):
        '''On setup a ScadParser is setup up for all unit tests'''
        self.analyser = Analyser()

    def test_recursive_let_module_pass(self):
        '''Check that you can use one let definition in the
        next one'''
        snippets = ['let (x = 1, y = x + 1)cube([x,y,y]);',
                    'let (x = 1, y = x + 1)cube([y,y,y]);']
        for snippet in snippets:
            success, messages = self.analyser.analyse_code(snippet)
            self.assertEqual(success, 1)
            self.assertEqual(len(messages), 0)

    def test_recursive_let_module_fail(self):
        '''Check let fails if the second definition is unknown'''
        success, messages = self.analyser.analyse_code('let (x = 1, y = z + 1)cube([x,y,y]);')
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "E2001")

    def test_recursive_let_module_warn(self):
        '''Check let warns if internal scope doesn't use all assigned vars'''
        success, messages = self.analyser.analyse_code('let (x = 1, y = x + 1)cube([x,x,x]);')
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].code, "W2007")
