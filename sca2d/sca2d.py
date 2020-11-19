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

    def parse_file(self, filename):
        try:
            with open(filename, 'r') as file_obj:
                scad_code = file_obj.read()
        except (OSError, IOError) as error:
            print(f"`{filename}`:0:0: F0002: Cannot open file.\n")
            return None
        try:
            tree = self._parser.parse(scad_code)
        except LarkError as error:
            err_str = "\n"+str(error)
            err_str = err_str.replace('\n', '\n   - ')
            print(f"`{filename}`:0:0: F0001: Cannot read file due to syntax error:{err_str}\n"
                  f"If you belive this is a bug in SCA2D please report it to us.\n")
            return None
        self._analysed_files[filename] = OuterScope(tree, filename)
        return self._analysed_files[filename]

    def analyse_file(self, filename, output_tree=False):
        """
        Runs sca2d on the imput file
        """
        #set defaults before running

        scope = self.parse_file(filename)
        if output_tree:
            with open('output.sca2d', 'w') as file_obj:
                file_obj.write(scope.tree.pretty())

        scope.analyse_tree()
        scope.print_messages()
        return True
