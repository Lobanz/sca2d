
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

    def pretty(self, indent=2, this_indent=0):
        indent_txt = ' '*this_indent

        return (indent_txt + "{\n" +
                indent_txt + " " +
                f"\n{indent_txt} ".join(self._printed_var_lists(indent, this_indent)) +
                "\n"+ indent_txt + "}")

    def _printed_var_lists(self, indent=2, this_indent=0):
        indent_txt = ' '*this_indent
        def print_list(plist):
            return '[' + ', '.join([str(item) for item in plist]) + ']'
        def print_scope_list(scopes):
            if len(scopes) == 0:
                return []
            return ('\n' + indent_txt + ' [\n'+
                    ',\n'.join([scope.pretty(indent, indent+this_indent) for scope in scopes]) +
                    '\n'+ indent_txt + ' ]')

        var_lists= [f"assigned_vars: {print_list(self._assigned_vars)}",
                    f"used_vars: {print_list(self._used_vars)}",
                    f"defined_modules: {print_list(self._defined_modules)}",
                    f"used_modules: {print_list(self._used_modules)}",
                    f"defined_functions: {print_list(self._defined_functions)}",
                    f"used_functions: {print_list(self._used_functions)}",
                    f"scopes: {print_scope_list(self._internal_scopes)}"]
        return var_lists

    def _record_message(self, tree, code, message):
        self.messages.append(Message(tree, code, message))

    def _parse_scope(self, overload_tree=None):
        '''This function should be able to parse all rules in `_terminated_statements`
        in the lark file. For any rules that are anonymous (starting with _) the rules
        inside the anonymous rule must be parsed'''
        if overload_tree is None:
            tree = self._tree
        else:
            tree = overload_tree
        for child in tree.children:
            if child.data == "variable_assignment":
                self._count_assignment(child)
            elif child.data == "module_def":
                self._count_module_definition(child)
            elif child.data == "function_def":
                self._count_function_definition(child)
            elif child.data == "module_call":
                self._count_module_call(child)
            elif child.data == "pointless_scope":
                self._parse_scope(child)
            elif child.data in ["for", "intersection_for", "let"]:
                self._count_let_and_for(child)
            elif child.data == "if":
                self._count_if(child)
            elif child.data in ["include_statement", "use_statement"]:
                self._count_use_include(child)

    def _count_assignment(self, assign_tree):
        assigned_var, used_vars, func_calls = utilities.parse_assignment(assign_tree)
        self._assigned_vars.append(assigned_var)
        self._used_vars += used_vars
        self._count_function_calls(func_calls)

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

    def _count_function_calls(self, func_call_trees):
        for func_call_tree in func_call_trees:
            name, args = self._parse_header(func_call_tree.children[0])
            n_kwargs, _ = self._parse_call_args(args)
            function_call = FunctionCall(name, len(args), n_kwargs, func_call_tree)
            self._used_functions.append(function_call)

    def _count_let_and_for(self, control_tree):
        control_assign_list = control_tree.children[0].children
        assigned_vars = []
        for assignment in  control_assign_list:
            assigned_var, used_vars, func_calls  = utilities.parse_assignment(assignment)
            assigned_vars.append(assigned_var)
            self._used_vars += used_vars
            self._count_function_calls(func_calls)

        control_scope = control_tree.children[1]
        self._add_control_scope(control_scope, assigned_vars)

    def _count_if(self, control_tree):
        control_condition = control_tree.children[0]
        var_list, func_calls = utilities.get_vars_and_funcs_in_expr(control_condition)
        self._used_vars += var_list
        self._count_function_calls(func_calls)

        control_scope = control_tree.children[1]
        self._add_control_scope(control_scope)
        if len(control_tree.children)>2:
            #If we are here then the if statment had an else
            control_scope = control_tree.children[3]
            self._add_control_scope(control_scope)

    def _count_use_include(self, statement_tree):
        self._record_message(statement_tree,
                             "E1001",
                             "`use` or `include` can only be used in the outer scope.")

    def _add_control_scope(self, control_scope, preassigned_vars=None):
        if utilities.is_termination(control_scope):
            scope = None
        else:
            scope = ControlScope(control_scope,
                                 parent=self,
                                 preassigned_vars=preassigned_vars )
            self._internal_scopes.append(scope)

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
                assigned_var, used_vars, func_calls  = utilities.parse_assignment(arg)
                assigned_vars.append(assigned_var)
                self._used_vars += used_vars
                self._count_function_calls(func_calls)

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
                assigned_var, used_vars, func_calls  = utilities.parse_assignment(arg)
                assigned_vars.append(assigned_var)
                self._used_vars += used_vars
                self._count_function_calls(func_calls)
                n_kwargs += 1
            else:
                var_list, func_calls = utilities.get_vars_and_funcs_in_expr(arg)
                self._used_vars += var_list
                self._count_function_calls(func_calls)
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

    def _parse_scope(self, overload_tree=None):
        '''
        Overloading parse scope as the expected scope is a simply an expression
        '''
        var_list, func_calls = utilities.get_vars_and_funcs_in_expr(self._tree)
        self._used_vars += var_list
        self._count_function_calls(func_calls)

class ModuleCallScope(ScopeContents):

    def __init__(self, tree, parent):
        super().__init__(tree, parent, top_level=False)

class ControlScope(ScopeContents):

    def __init__(self, tree, parent, preassigned_vars):
        super().__init__(tree, parent, top_level=False, preassigned_vars=preassigned_vars)
