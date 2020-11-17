'''
SCA2D is an experimental static code analyser for OpenSCAD.
'''

import os
from lark import Lark
from lark.tree import Tree
from lark.exceptions import LarkError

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
        self._filename = None
        self._tree = None
        self._scad_code = None
        self._set_defaults()

    def _set_defaults(self):
        self._filename = "Unknown"
        self._tree = None
        self._scad_code = ""

    def analyse_file(self, filename,output_tree=False):
        """
        Runs sca2d on the imput file
        """
        #set defaults before running
        self._set_defaults()
        self._filename = filename
        with open(self._filename, 'r') as file_obj:
            self._scad_code = file_obj.read()
        try:
            self._tree = self._parser.parse(self._scad_code)
        except LarkError as error:
            print(f"Unable to parse file `{self._filename}` due to syntax error.\n"
                  f"If you belive this is a bug in SCA2D please report it to us.\n\n{error}")
            return False
        if output_tree:
            with open('output.sca2d', 'w') as file_obj:
                file_obj.write(self._tree.pretty())
        self._analyse_scad()
        return True

    def _print_warning(self, subtree, code, message):
        print(f'{self._filename}:{subtree.line}:{subtree.column}: {code}: {message}')

    def _analyse_scad(self):
        self._warn_pointless_termination()
        self._warn_pointless_scope()
        self._warn_complicated_argument()

    def _warn_pointless_termination(self):
        subtrees = _get_all_matching_subtrees(self._tree, 'pointless_termination')
        for tree in subtrees:
            self._print_warning(tree, "W0001", "Semicolon not required.")

    def _warn_pointless_scope(self):
        subtrees = _get_all_matching_subtrees(self._tree, 'pointless_scoped_block')
        for tree in subtrees:
            self._print_warning(tree, "W0002", "Empty scope.")

    def _warn_complicated_argument(self):
        subtrees = _get_all_matching_subtrees(self._tree, 'arg')
        for tree in subtrees:
            tokens = _get_all_tokens(tree)
            n_tokens = len(tokens)
            if n_tokens>=8:
                self._print_warning(tree,
                                    "W1001",
                                    f"Overly complicated argument contains {n_tokens} tokens.")


def _get_all_matching_subtrees(tree, tree_name):
    subtrees = []
    for child in tree.children:
        if isinstance(child, Tree):
            if child.data == tree_name:
                subtrees.append(child)
            subtrees += _get_all_matching_subtrees(child, tree_name)
    return subtrees

def _get_all_matching_tokens(tree, token):
    tokens = []
    for child in tree.children:
        if isinstance(child, Tree):
            tokens += _get_all_matching_tokens(child, token)
        else:
            if child.type == token:
                tokens.append(child)
    return tokens

def _get_all_tokens(tree):
    tokens = []
    for child in tree.children:
        if isinstance(child, Tree):
            tokens += _get_all_tokens(child)
        else:
            tokens.append(child)
    return tokens
