'''
SCA2D is an experimental static code analyser for OpenSCAD.
'''


import os
from lark import Lark


class ScadParser():
    '''
    This is the main parser for the scad.
    '''
    def __init__(self):
        self._parser = self._create_parser()

    def _create_parser(self):
        sca2d_dir = os.path.dirname(__file__)
        lark_dir = os.path.join(sca2d_dir, 'lark')
        scad_lark_filename = os.path.join(lark_dir, 'scad.lark')

        with open(scad_lark_filename, 'r') as scad_lark_file:
            scad_lark = scad_lark_file.read()
        return Lark(scad_lark)

    def parse(self, scad):
        '''
        The input should be a string containing scad code as a Lark
        Tree
        '''
        return self._parser.parse(scad)
