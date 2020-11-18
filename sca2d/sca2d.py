'''
SCA2D is an experimental static code analyser for OpenSCAD.
'''

import os
from lark import Lark
from lark.exceptions import LarkError
from sca2d.outerscope import OuterScope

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
        return Lark(scad_lark, propagate_positions=True)

    def parse(self, scad):
        '''
        The input should be a string containing scad code.
        '''
        return self._parser.parse(scad)

class Analyser:
    """
    This will parse scad to get a parse tree and then analyse if for possible
    code problems.
    """

    def __init__(self):
        self._parser = ScadParser()
        self._analysed_files = {}

    def analyse_file(self, filename, output_tree=False):
        """
        Runs sca2d on the imput file
        """
        #set defaults before running

        with open(filename, 'r') as file_obj:
            scad_code = file_obj.read()
        try:
            tree = self._parser.parse(scad_code)
        except LarkError as error:
            print(f"Unable to parse file `{filename}` due to syntax error.\n"
                  f"If you belive this is a bug in SCA2D please report it to us.\n\n{error}")
            return False
        if output_tree:
            with open('output.sca2d', 'w') as file_obj:
                file_obj.write(tree.pretty())
        self._analysed_files[filename] = OuterScope(tree, filename)
        return True
