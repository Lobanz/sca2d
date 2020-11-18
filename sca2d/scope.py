
from dataclasses import dataclass
from lark.tree import Tree
from sca2d import utilities
from sca2d.scadclasses import Variable, ModuleDef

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
        def print_list(plist):
            print([str(item) for item in plist])
            return '[' + ', '.join([str(item) for item in plist]) + ']'
        return (f"[assigned_vars: {print_list(self._assigned_vars)}, "
                f"used_vars: {print_list(self._used_vars)}, "
                f"scopes: {print_list(self._internal_scopes)}")

    def _record_message(self, tree, code, message):
        self.messages.append(Message(tree, code, message))

    def _count_assignment(self, assign_tree):
        assigned_var, used_vars = utilities.parse_assignment(assign_tree)
        self._assigned_vars.append(assigned_var)
        self._used_vars += used_vars

    def _count_module_definition(self, mod_def_tree):
        name, args = self._parse_header(mod_def_tree.children[0])
        n_kwargs, module_vars = self._parse_def_args(args)
        module_scope = ModuleDefScope(mod_def_tree.children[1],
                                      parent=self,
                                      preassigned_vars=module_vars)
        module_def = ModuleDef(name, len(args), n_kwargs, mod_def_tree, module_scope)
        self._internal_scopes.append(module_scope)
        self._defined_modules.append(module_def)

    def _parse_scope(self):
        '''This function should be able to parse all rules in `_terminated_statements`
        in the lark file. For any rules that are anonymous (starting with _) the rules
        inside the anonymous rule must be parsed'''
        for child in self._tree.children:
            if child.data == "variable_assignment":
                self._count_assignment(child)
            if child.data == "module_def":
                self._count_module_definition(child)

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

class ModuleDefScope(ScopeContents):

    def __init__(self, tree, parent, preassigned_vars):
        super().__init__(tree, parent, top_level=False, preassigned_vars=preassigned_vars)
