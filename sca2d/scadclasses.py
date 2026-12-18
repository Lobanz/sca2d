"""
This module contains simple classes to provide easy access to
information about certain objects parsed from the .scad file.
"""

from __future__ import annotations
from dataclasses import dataclass
from lark import Tree, Token
from sca2d.definitions import CustomArgDef

# Avoid circular imports by importing utilities instead of in definitions where it used


class DummyMeta:
    """A dummy lark Meta object mirroring lark.tree.Meta for use in DummyTree."""

    def __init__(self, line=1, column=1):
        self.line = line
        self.column = column
        self.end_line = line
        self.end_column = column


class DummyTree:
    """
    A dummy lark tree. Used for the message class when no tree is available.
    Returns one for line or column if not set. It is not subclassed from Tree
    so it may not behave as expected.
    """

    def __init__(self, data=None, line=1, column=1):
        if data is None:
            self.data = "Dummy"
        else:
            self.data = data
        self.children = []
        self.meta = DummyMeta(line, column)


class DummyToken:
    """
    A dummy lark token. Used for the message class when no tree is available.
    Returns one for line or column if not set. It is not subclassed from Token
    so it may not behave as expected.
    """

    def __init__(self, type_name=None, value=None, line=1, column=1):
        if type_name is None:
            self._type_name = "Dummy"
        else:
            self._type_name = type_name
        if value is None:
            self.value = "Dummy"
        else:
            self.value = value
        self._line = line
        self._column = column

    @property
    def type(self):
        """
        Returns the "type" of token as defined in grammar.
        """
        return self._type_name

    @property
    def line(self):
        """
        Line number of the token
        """
        return self._line

    @property
    def column(self):
        """
        Column number of the token
        """
        return self._column

    @property
    def end_line(self):
        """
        The end line number of the token
        """
        return self._line

    @property
    def end_column(self):
        """
        The end column number of the token
        """
        return self._column


class ScadDef:
    """
    A base class for ModuleDef and FunctionDef
    """

    def __init__(
        self, name, arg_definition, tree, scope, included_by=None, filename=None
    ):
        self.name = name
        self._arg_definition = arg_definition
        self.tree = tree
        self.scope = scope
        self.included_by = included_by
        # The file this is defined in; None for built-in definitions.
        self.filename = filename
        # Doc string for this class
        self.docs = None

    @property
    def arg_definition(self):
        """The parameters in the definition, as Variables, or a CustomArgDef."""
        return self._arg_definition

    def check_call(self, call):
        """
        For a given module call check if input arguments are defined appropriately.
        Return a list of messages for any issue.
        """
        if isinstance(self._arg_definition, CustomArgDef):
            return self._arg_definition.check_call(call)

        messages = []

        n_args_called = len(
            [arg for arg in call.assigned_arguments if not arg.is_special()]
        )
        n_args = len(self._arg_definition)
        n_kwargs = len([arg for arg in self._arg_definition if arg.is_kwarg])
        if n_args_called > n_args:
            messages.append(["W3001", call.tree])
        elif n_args_called < n_args - n_kwargs:
            messages.append(["W3002", call.tree])
        count_ok = not messages

        # Each argument is checked whatever the count: a misspelled keyword
        # (W3003) or an argument given twice (W3005) is a mistake either way.
        assigned = [0] * n_args
        for i, arg in enumerate(call.assigned_arguments):
            if isinstance(arg, UnnamedArgument):
                # A positional argument past the last parameter is already W3001.
                if i < n_args:
                    assigned[i] += 1
            else:
                if arg in self._arg_definition:
                    assigned[self._arg_definition.index(arg)] += 1
                elif not arg.is_special():
                    messages.append(["W3003", arg.tree, [arg.name]])
        for arg, times_assigned in zip(self._arg_definition, assigned):
            # A missing required argument is already reported as W3002 when the
            # count is short, so W3004 names it only when the count passed.
            if times_assigned == 0 and not arg.is_kwarg and count_ok:
                messages.append(["W3004", call.tree, [arg.name]])
            if times_assigned > 1:
                messages.append(["W3005", call.tree, [arg.name]])

        return messages

    def __str__(self):
        return self.name

    def __eq__(self, other):
        if isinstance(other, str):
            return self.name == other
        return self.name == other.name

    @property
    def arguments(self) -> list[Variable]:
        """The arguments for this function definition."""
        return self._arg_definition


class ModuleDef(ScadDef):
    """
    A class for a module definition. Contains the name of the defined module.
    The number of args (inc. kwargs) and the number of kwargs. The original
    Lark tree and and the ScopeContents for this definition.
    """

    def __repr__(self):
        return "<sca2d.scadclasses.ModuleDef " + self.name + ">"


class FunctionDef(ScadDef):
    """
    A class for a function definition. Contains the name of the defined function
    The number of args (inc. kwargs) and the number of kwargs. The original
    Lark tree and and the ScopeContents for this definition.
    """

    def __repr__(self):
        return "<sca2d.scadclasses.FunctionDef " + self.name + ">"


@dataclass
class ModuleCall:
    """
    A class for a module call. Contains the name of the called module.
    The number of args (inc. kwargs) and the number of kwargs. The original
    Lark tree and and the ScopeContents for this definition. A new ModuleCall
    object is created each time the module is called. Using ModuleCall.tree
    the position in the scad file can be located.
    """

    name: str
    # total number of arguments including keyword arguments
    assigned_arguments: list
    tree: Tree
    scope: object

    def __str__(self):
        return self.name

    def __repr__(self):
        return "<sca2d.scadclasses.ModuleCall " + self.name + ">"

    def __eq__(self, other):
        if isinstance(other, str):
            return self.name == other
        return self.name == other.name

    @property
    def is_terminated_call(self):
        """Return boolean. True if call is terminated with ;"""
        return self.scope is None

    @property
    def has_implicit_scope(self):
        """Return boolean. True if module call has an implicit
        scope. i.e. has a scope not defined with braces."""
        if not self.is_terminated_call:
            start = [
                self.scope.tree.meta.line,
                self.scope.tree.meta.column,
            ]
            end = [
                self.scope.tree.meta.end_line,
                self.scope.tree.meta.end_column,
            ]
            scope_text = self.scope.text_range(start, end)
            return not scope_text.startswith("{")
        return False


@dataclass
class FunctionCall:
    """
    A class for a function call. Contains the name of the called function.
    The number of args (inc. kwargs) and the number of kwargs. The original
    Lark tree and and the ScopeContents for this definition. A new FunctionCall
    object is created each time the function is called. Using FunctionCall.tree
    the position in the scad file can be located.
    """

    name: str
    # total number of arguments including keyword arguments
    assigned_arguments: list
    tree: Tree

    def __str__(self):
        return self.name

    def __repr__(self):
        return "<sca2d.scadclasses.FunctionCall " + self.name + ">"

    def __eq__(self, other):
        if isinstance(other, str):
            return self.name == other
        return self.name == other.name


class Variable:
    """
    A class for a scad variable.

    A new Variable object is created each time the variable is used or defined.

    It may be a function argument.

    Using Variable.tree the position in the scad file can be located.
    """

    def __init__(self, token):
        if isinstance(token, Tree):
            self._tree = token
            token = token.children[0]
        elif isinstance(token, (Token, DummyToken)):
            if token.type != "VARIABLE":
                raise ValueError("Cannot make a variable from a non-variable Token")
            self._tree = DummyTree(line=token.line or 1, column=token.column or 1)
        else:
            raise TypeError(
                f"Cannot make a variable from a {type(token)}."
                " Expecting a Tree or Token."
            )
        self.name = token.value
        self.token = token
        self.included_by = None

        # Defined as a keyword argument.
        # Set for arguments in module and function definitions only.
        self.is_kwarg = False
        # The default value if this is a keyword argument.
        # Set for arguments in module and function definitions only.
        self.default = None

    def __str__(self):
        return self.name

    def __repr__(self):
        return "<sca2d.scadclasses.Variable " + self.name + ">"

    def __eq__(self, other):
        if isinstance(other, str):
            return self.name == other
        return self.name == other.name

    @property
    def tree(self):
        """
        Returns the tree for the variable, for locating its position in the scad file.
        """
        return self._tree

    def is_special(self):
        """
        Returns whether this is an OpenSCAD "special variable" these are ones beginning with $
        """
        return self.name.startswith("$")

    @property
    def default_is_undef(self):
        """True if this is a keyword argument and the default is set to "undef"."""
        return self.default.data == "undef"


class UseIncStatment:
    """
    Class for a scad use or include statement
    """

    def __init__(self, tree, calling_file):
        self.filename = tree.children[0].value
        self.tree = tree
        self.calling_file = calling_file

    def __str__(self):
        return self.filename

    def __repr__(self):
        return f"<sca2d.scadclasses.UseIncStatment: {self.filename}>"

    def __eq__(self, other):
        if isinstance(other, str):
            return self.filename == other
        if isinstance(other, UseIncStatment):
            return self.filename == other.filename
        return False


class UnnamedArgument:
    """
    A class for input arguments that are unnamed
    """

    def __init__(self, tree):
        self.tree = tree

    def is_special(self):
        """
        Returns whether this is an OpenSCAD "special variable" , an unnamed argument is
        never a special variable
        """
        return False
