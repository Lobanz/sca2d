'''Testing simple parsing examples'''

import unittest
from sca2d import ScadParser


class ParserTestCase(unittest.TestCase):
    '''Simple parsing example. Not real-world scripts'''

    def setUp(self):
        '''On setup a ScadParser is setup up for all unit tests'''
        self.parser = ScadParser()

    def test_assignmnet(self):
        '''Tests simple assignment, currently only fails if there is a
        parse error'''
        tree = self.parser.parse('a = 1 + 1 / 2;')
        #TODO: Do checks rather than just print this.
        print(tree.pretty())

    def test_method_chain(self):
        '''Parse methods chained together in different ways.'''
        tree = self.parser.parse('foo(a,b)bar();')
        tree2 = self.parser.parse('foo(a,b){bar();}')
        self.assertEqual(tree,tree2)
        #TODO: Stop printing this once tree format stabilises
        print(tree.pretty())
