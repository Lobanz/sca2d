'''
SCA2D is an experimental static code analyser for OpenSCAD.
'''

import os
from dataclasses import dataclass
from lark import Lark
from lark.exceptions import LarkError
from lark.tree import Tree
from sca2d import utilities

@dataclass
class Message:
    """Class for storing the analysis messages."""
    tree: Tree
    code: str
    message: str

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


class ScopeContents:
    def __init__(self, tree, parent):
        self._assigned_vars = []
        self._used_vars = []
        self._tree = tree
        self._parent = parent
        self.messages = []
        self._parse_scope()

    def _record_message(self, tree, code, message):
        self.messages.append(Message(tree, code, message))

    def _parse_assignment(self, assign_tree):
        assigned_var_token = assign_tree.children[0].children[0]
        expr = assign_tree.children[1]
        self._assigned_vars.append(assigned_var_token)
        self._used_vars += utilities.get_all_matching_tokens(expr , 'VARIABLE')

    def _module_definition(self, mod_def_tree):
        name, args = self._parse_header(mod_def_tree.children[0])

        for arg in args:
            if arg.data == 'kwarg':
                pass #TODO
            elif arg.data == 'variable':
                pass #TODO
            else:
                self._record_message(arg,
                                     "E0001",
                                     "Argument in module definition should be a variable"
                                     " or a variable with default value.")

    def _parse_scope(self):
        '''This function should be able to parse all rules in `_terminated_statements`
        in the lark file. For any rules that are anonymous (starting with _) the rules
        inside the anonymous rule must be parsed'''
        for child in self._tree.children:
            if child.data == "variable_assignment":
                self._parse_assignment(child)
            if child.data == "module_def":
                self._module_definition(child)

    def _parse_header(self, header_tree):
        name = header_tree.children[0].children[0].value
        arg_trees = header_tree.children[1:]
        if utilities.is_empty_arg(arg_trees[0]):
            args = []
        else:
            args = [tree.children[0] for tree in arg_trees]
        return name, args

class OuterScope(ScopeContents):
    def __init__(self, tree, filename):
        super().__init__(tree, None)
        self._filename = filename
        self._analyse_tree()
        self._print_messages()

    def _print_messages(self):
        for message in self.messages:
            line = message.tree.line
            column = message.tree.column
            code = message.code
            message_text = message.message
            print(f'{self._filename}:{line}:{column}: {code}: {message_text}')

    def _analyse_tree(self):
        """
        Perform full tree analysis for some simple things.
        """
        self._check_pointless_termination()
        self._check_pointless_scope()
        self._check_complicated_argument()

    def _check_pointless_termination(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'pointless_termination')
        for tree in subtrees:
            self._record_message(tree, "W0001", "Semicolon not required.")

    def _check_pointless_scope(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'pointless_scoped_block')
        for tree in subtrees:
            self._record_message(tree, "W0002", "Empty scope.")

    def _check_complicated_argument(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'arg')
        for tree in subtrees:
            tokens = utilities.get_all_tokens(tree)
            n_tokens = len(tokens)
            if n_tokens>=8:
                self._record_message(tree,
                                     "W1001",
                                     f"Overly complicated argument contains {n_tokens} tokens.")
