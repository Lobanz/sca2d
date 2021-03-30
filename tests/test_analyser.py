'''Testing simple parsing examples'''

import unittest
from sca2d import Analyser


class AnalyserTestCase(unittest.TestCase):
    '''Test analyser on simple scripts'''

    def setUp(self):
        '''On setup a ScadParser is setup up for all unit tests'''
        self.analyser = Analyser()


    def test_recursive_let(self):
        '''Check that you can use one let definition in the
        next one'''
        success, messages = self.analyser.analyse_code('let (x = 1, y = x + 1)cube([x,y,y]);')
        self.assertEqual(success, 1)
        self.assertEqual(len(messages), 0)
