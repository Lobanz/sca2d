'''
This module defines the OuterScope class. This is the main class needed by
sca2d to analyse the scad code.
'''

from copy import copy
from sca2d.scope import ScopeContents
from sca2d import utilities
from sca2d.scadclasses import UseIncStatment
from sca2d.definitions import SCAD_VARS, SCAD_MODS, SCAD_FUNCS

class OuterScope(ScopeContents):
    """
    This is a child class of ScopeContents but is the only class you should
    need to create. It will recursively create ScopeContents for each internal
    scope. Compared to all other ScopeContents classes it has some extra variables
    for storing used and included files as well as the filename of the file being
    analysed.
    """

    def __init__(self, tree, filename):
        self._filename = filename
        self._used_files = []
        self._included_files = []
        super().__init__(tree, None, top_level=True)

    @property
    def filename(self):
        '''
        Returns the name of the file this outer scope represents.
        '''
        return self._filename

    @property
    def used_files(self):
        '''
        Returns a list of the files used as UseIncStatment objects.
        '''
        return copy(self._used_files)

    @property
    def included_files(self):
        '''
        Returns a list of the files included as UseIncStatment objects.
        '''
        return copy(self._included_files)

    def _printed_var_lists(self, indent=2, this_indent=0):
        def print_list(plist):
            return '[' + ', '.join([str(item) for item in plist]) + ']'
        var_lists = [f"included_files: {print_list(self._included_files)}",
                     f"used_files: {print_list(self._used_files)}"]
        var_lists += super()._printed_var_lists(indent, this_indent)
        return var_lists

    def _count_use_include(self, statement_tree):
        if statement_tree.data == 'use_statement':
            self._used_files.append(UseIncStatment(statement_tree, self._filename))
        else:
            self._included_files.append(UseIncStatment(statement_tree, self._filename))

    def print_messages(self, colour=False):
        """
        Print all collected messages for this file.
        """
        all_messages = self.collate_messages()
        all_messages.sort(key=lambda msg: (msg.line, msg.column))
        for message in all_messages:
            print(message.pretty(self._filename, colour=colour))

    def analyse_tree(self, parsed_files):
        """
        Perform analysis of the full tree and sub-scopes.
        """
        self._check_pointless_termination()
        self._check_pointless_scope()
        self._check_complicated_argument()
        self._check_defintions(parsed_files)

    def _check_defintions(self, parsed_files):
        all_def_var = copy(SCAD_VARS)
        all_def_mod = copy(SCAD_MODS)
        all_def_func = copy(SCAD_FUNCS)

        #To get the definitions from use and included files we run the same import
        #as any other file including this file with an include statment. We just
        # do not count the definitions from this file. Hence count_own being off.
        [var_defs, mod_defs, func_defs] = self.get_external_defintions(parsed_files,
                                                                       count_own=False)
        all_def_var += var_defs
        all_def_mod += mod_defs
        all_def_func += func_defs

        self.propogate_defs_and_use(all_def_var, all_def_mod, all_def_func)

    def get_external_defintions(self,
                                parsed_files,
                                breadcrumbs=None,
                                count_own=True,
                                inc_only=False):
        """
        The definitions passed onto a file that when this file is included with and
        include statment. Count own should only be false when this is being called
        from itself.
        """
        if breadcrumbs is None:
            breadcrumbs = []
        else:
            breadcrumbs = copy(breadcrumbs)
        if self._filename in breadcrumbs:
            print(f"`{self._filename}`:{self._tree.line}:{self._tree.column}:"
                  f" F0003: Cannot include {self._filename} as the include definitions"
                  f" form a loop.\n [{' > '.join(breadcrumbs)}]")
        breadcrumbs.append(self._filename)

        all_def_var = []
        all_def_mod = []
        all_def_func = []
        if count_own:
            all_def_var += self._assigned_vars
            all_def_mod += self._defined_modules
            all_def_func += self._defined_functions

        if not inc_only:
            for used_file in self._used_files:
                used_scope = _get_scope(used_file, parsed_files)
                if used_scope is None:
                    # File has not been parsed, warning already printed
                    #TODO: The analyser should save the message and pass it to here
                    continue
                [_, mod_defs, func_defs] = used_scope.get_external_defintions(parsed_files,
                                                                              breadcrumbs,
                                                                              inc_only=True)
                all_def_mod += mod_defs
                all_def_func += func_defs

        for inc_file in self._included_files:
            inc_scope = _get_scope(inc_file, parsed_files)
            if inc_scope is None:
                # File has not been parsed, warning already printed
                #TODO: The analyser should save the message and pass it to here
                continue
            def_var, def_mod, def_func = inc_scope.get_external_defintions(parsed_files,
                                                                           breadcrumbs,
                                                                           inc_only=inc_only)
            all_def_var += def_var
            all_def_mod += def_mod
            all_def_func += def_func

        return all_def_var, all_def_mod, all_def_func

    def get_use_defintions(self):
        """
        The definitions passed onto a file that when this file is used with a
        `use` statment.
        """
        return self._defined_modules, self._defined_functions

    def _check_pointless_termination(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'pointless_termination')
        for tree in subtrees:
            self._record_message("I0001", tree)

    def _check_pointless_scope(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'pointless_scoped_block')
        for tree in subtrees:
            self._record_message("I0002", tree)

    def _check_complicated_argument(self):
        subtrees = utilities.get_all_matching_subtrees(self._tree, 'arg')
        for tree in subtrees:
            tokens = utilities.get_all_tokens(tree)
            n_tokens = len(tokens)
            if n_tokens>=8:
                self._record_message("I1001", tree, [n_tokens])

    def _check_invalid_attributes(self):
        attrs = utilities.get_all_matching_tokens(self._tree, "ATTRIBUTE")
        for attr in attrs:
            if attr.value not in ['x', 'y', 'z']:
                self._record_message("E2004", attr)

def _get_scope(use_inc_statement, parsed_files):
    filename = utilities.locate_file(use_inc_statement)
    if filename  in parsed_files:
        return parsed_files[filename]
    return None
