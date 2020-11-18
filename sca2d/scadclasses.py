
from dataclasses import dataclass
from lark.tree import Tree

@dataclass
class ModuleDef:
    name: str
    # total number of arguments including keyword arguments
    n_args: int
    n_kwargs: int
    tree: Tree
    scope: object

    def __str__(self):
        return self.name

@dataclass
class FunctionDef:
    name: str
    # total number of arguments including keyword arguments
    n_args: int
    n_kwargs: int
    tree: Tree
    scope: object

    def __str__(self):
        return self.name

@dataclass
class ModuleCall:
    name: str
    # total number of arguments including keyword arguments
    n_args: int
    n_kwargs: int
    tree: Tree
    scope: object

    def __str__(self):
        return self.name

@dataclass
class FunctionCall:
    name: str
    # total number of arguments including keyword arguments
    n_args: int
    n_kwargs: int
    tree: Tree

    def __str__(self):
        return self.name

class Variable:

    def __init__(self, token):
        if isinstance(token, Tree):
            token = token.children[0]
        if token.type != 'VARIABLE':
            raise ValueError('Cannot make a variable from a non-variable Token')
        self.name = token.value
        self.token = token

    def __str__(self):
        return self.name
