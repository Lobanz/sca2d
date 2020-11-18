
from dataclasses import dataclass
from lark.tree import Tree
from sca2d import utilities
from sca2d.scadclasses import Variable, ModuleDef, FunctionDef, ModuleCall, FunctionCall

@dataclass
class Message:
    """Class for storing the analysis messages."""
    tree: Tree
    code: str
    message: str

class ScopeContents:
    def __init__(self, tree, parent, top_level, preassigned_vars=None):
        if not top_level:
            if not isinstance(parent, ScopeContents):
                raise ValueError("Non top-level scopes require a parent scope.")
        if preassigned_vars is None:
            self._assigned_vars = []
        else:
            self._assigned_vars = preassigned_vars
        self._used_vars = []
        self._tree = tree
        self._defined_modules = []
        self._used_modules = []
        self._defined_functions = []
        self._used_functions = []
        self._internal_scopes = []
        self._parent = parent
        self.messages = []
        self._parse_scope()

    def __str__(self):
        printstr = self.pretty(0,0)
        printstr = printstr.replace('\n','')
        printstr = printstr.replace(' ','')
        printstr = printstr.replace(',',', ')
        return printstr

    def pretty(self, indent=3, this_indent=0):
        indent_txt = ' '*this_indent

        def print_list(plist):
            return '[' + ', '.join([str(item) for item in plist]) + ']'

        def print_scope_list(scopes):
            if len(scopes) == 0:
                return []
            else:
                return ('\n' + indent_txt + ' [\n'+
                        indent_txt +
                        ',\n'.join([scope.pretty(indent, indent+this_indent) for scope in scopes]) +
                        indent_txt + '\n ]')
        return (indent_txt + "{\n" +
                indent_txt + f" assigned_vars: {print_list(self._assigned_vars)}, \n" +
                indent_txt + f" used_vars: {print_list(self._used_vars)}, \n" +
                indent_txt + f" scopes: {print_scope_list(self._internal_scopes)} \n" +
                indent_txt + "}")

    def _record_message(self, tree, code, message):
        self.messages.append(Message(tree, code, message))

    def _parse_scope(self):
        '''This function should be able to parse all rules in `_terminated_statements`
        in the lark file. For any rules that are anonymous (starting with _) the rules
        inside the anonymous rule must be parsed'''
        for child in self._tree.children:
            if child.data == "variable_assignment":
                self._count_assignment(child)
            elif child.data == "module_def":
                self._count_module_definition(child)
            elif child.data == "function_def":
                self._count_function_definition(child)
            elif child.data == "module_call":
                self._count_module_call(child)
            elif child.data == "function_call":
                self._count_function_call(child)

    def _count_assignment(self, assign_tree):
        assigned_var, used_vars = utilities.parse_assignment(assign_tree)
        self._assigned_vars.append(assigned_var)
        self._used_vars += used_vars

    def _count_module_definition(self, mod_def_tree):
        name, args = self._parse_header(mod_def_tree.children[0])
        n_kwargs, module_vars = self._parse_def_args(args)
        module_scope = mod_def_tree.children[1]
        if utilities.is_termination(module_scope):
            scope = None
        else:
            scope = ModuleDefScope(module_scope,
                                   parent=self,
                                   preassigned_vars=module_vars)
            self._internal_scopes.append(scope)
        module_def = ModuleDef(name, len(args), n_kwargs, mod_def_tree, scope)
        self._defined_modules.append(module_def)

    def _count_function_definition(self, func_def_tree):
        name, args = self._parse_header(func_def_tree.children[0])
        n_kwargs, module_vars = self._parse_def_args(args)
        function_scope = func_def_tree.children[1]
        if utilities.is_termination(function_scope):
            scope = None
        else:
            scope = FunctionDefScope(function_scope,
                                     parent=self,
                                     preassigned_vars=module_vars)
            self._internal_scopes.append(scope)
        function_def = FunctionDef(name, len(args), n_kwargs, func_def_tree, scope)
        self._defined_functions.append(function_def)

    def _count_module_call(self, mod_call_tree):
        name, args = self._parse_header(mod_call_tree.children[0])
        n_kwargs, _ = self._parse_call_args(args)
        module_scope = mod_call_tree.children[1]
        if utilities.is_termination(module_scope):
            scope = None
        else:
            scope = ModuleCallScope(module_scope, parent=self)
            self._internal_scopes.append(scope)
        module_call = ModuleCall(name, len(args), n_kwargs, mod_call_tree, scope)
        self._used_modules.append(module_call)

    def _count_function_call(self, func_call_tree):
        name, args = self._parse_header(func_call_tree.children[0])
        n_kwargs, _ = self._parse_call_args(args)
        function_call = FunctionCall(name, len(args), n_kwargs, func_call_tree)
        self._used_functions.append(function_call)

    def _parse_header(self, header_tree):
        name = header_tree.children[0].children[0].value
        arg_trees = header_tree.children[1:]
        if utilities.is_empty_arg(arg_trees[0]):
            args = []
        else:
            args = [tree.children[0] for tree in arg_trees]
        return name, args

    def _parse_def_args(self, args):
        assigned_vars = []
        n_kwargs = 0
        for arg in args:
            if arg.data == 'kwarg':
                assigned_var, used_vars = utilities.parse_assignment(arg)
                assigned_vars.append(assigned_var)
                self._used_vars += used_vars
                n_kwargs += 1
            elif arg.data == 'variable':
                assigned_vars.append(Variable(arg.children[0]))
                if n_kwargs>0:
                    self._record_message(arg,
                                         "E0002",
                                         "Defining an non-keyword argument after a"
                                         "keyword argument.")
            else:
                self._record_message(arg,
                                     "E0001",
                                     "Argument in definition should be a variable"
                                     " or a variable with default value.")
        return n_kwargs, assigned_vars

    def _parse_call_args(self, args):
        assigned_vars = []
        n_kwargs = 0
        for arg in args:
            if arg.data == 'kwarg':
                assigned_var, used_vars = utilities.parse_assignment(arg)
                assigned_vars.append(assigned_var)
                self._used_vars += used_vars
                n_kwargs += 1
            else:
                self._used_vars += utilities.get_vars_in_expr(arg)
                if n_kwargs>0:
                    self._record_message(arg,
                                         "E0002",
                                         "Defining an non-keyword argument after a"
                                         "keyword argument.")

        return n_kwargs, assigned_vars

class ModuleDefScope(ScopeContents):

    def __init__(self, tree, parent, preassigned_vars):
        super().__init__(tree, parent, top_level=False, preassigned_vars=preassigned_vars)

class FunctionDefScope(ScopeContents):
    '''
    Making a whole class for this scope is perhaps overkill as
    functions are simply an expression. However this exists to be
    future-proof and consistent.
    '''

    def __init__(self, tree, parent, preassigned_vars):
        super().__init__(tree,
                         parent,
                         top_level=False,
                         preassigned_vars=preassigned_vars)

    def _parse_scope(self):
        '''
        Overloading parse scope as the expected scope is a simply an expression
        '''
        self._used_vars += utilities.get_vars_in_expr(self._tree)

class ModuleCallScope(ScopeContents):

    def __init__(self, tree, parent):
        super().__init__(tree, parent, top_level=False)
