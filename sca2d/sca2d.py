'''
SCA2D is an experimental static code analyser for OpenSCAD.
'''

import os
from lark import Lark
from lark.exceptions import LarkError
from sca2d.outerscope import OuterScope
from sca2d.scadclasses import UseIncStatment
from sca2d.utilities import locate_file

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
        self._parsed_files = {}

    def parse_file(self, file_reference):
        '''
        Parses the input file returns an OuterScope object. This object is also stored by the
        Analyzer for future use. The input can either be a string containing the file path or
        a UseIncStatment object created when a scad file parses a use or include statment.
        '''
        if isinstance(file_reference, str):
            filename = file_reference
        elif isinstance(file_reference, UseIncStatment):
            filename = locate_file(file_reference)
        else:
            raise TypeError('Analyser.parse_file cannot accept an input of type '
                            f'{type(file_reference)}')

        if filename in self._parsed_files:
            return None
        print(f'parsing {filename}')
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
        self._parsed_files[filename] = OuterScope(tree, filename)
        return self._parsed_files[filename]

    def analyse_file(self, filename, output_tree=False, colour=False):
        """
        Runs sca2d on the imput file
        """
        #set defaults before running

        scope = self.parse_file(filename)
        if scope is None:
            return False
        if output_tree:
            with open('output.sca2d', 'w') as file_obj:
                file_obj.write(scope.tree.pretty())

        self._parse_required_files(scope)

        scope.analyse_tree(self._parsed_files)
        scope.print_messages(colour)
        return True

    def _parse_required_files(self, scope, inc_only=False):
        '''
        Looping through all files here and then looping through again
        inside the outer scope may need to change once we allow running
        multiple files at once!
        '''
        # This hurts my head a little but it seems that the include/use chain can
        # works as follows:
        # Includes will read "used" files and included files
        # Used files will only inlcude files
        # However once there is one use in a chain an include will no longer use files!!

        if not inc_only:
            used_files = scope.used_files
            for used_file in used_files:
                used_scope = self.parse_file(used_file)
                if used_scope is not None:
                    self._parse_required_files(used_scope, inc_only=True)

        included_files = scope.included_files
        for inc_file in included_files:
            inc_scope = self.parse_file(inc_file)
            if inc_scope is not None:
                self._parse_required_files(inc_scope, inc_only=inc_only)
