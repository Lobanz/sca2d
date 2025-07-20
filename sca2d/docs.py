"""Create API documentation for OpenSCAD code."""

from lark.lexer import Token

from sca2d import utilities
from sca2d import scadclasses


def format_default(arg, scad):
    """Format the default value for a kwarg into a string."""
    scad_builtins = ["undef", "false", "undef"]
    var_type = arg.default.data
    if var_type in scad_builtins:
        return var_type
    tree = arg.default
    if len(tree.children) == 1 and isinstance(tree.children[0], Token):
        return tree.children[0].value
    return utilities.get_text_from_tree(scad, tree)


def format_args(args, scad):
    """Format an argument into a string."""
    arg_strings = []
    for arg in args:
        if arg.is_kwarg:
            arg_strings.append(f"{arg.name}={format_default(arg, scad)}")
        else:
            arg_strings.append(arg.name)
    return arg_strings


def format_def(definition, scad):
    """Format an module or function definition into a string."""
    args = format_args(definition.arguments, scad)
    if isinstance(definition, scadclasses.FunctionDef):
        start = f"function {definition.name}("
    elif isinstance(definition, scadclasses.ModuleDef):
        start = f"module {definition.name}("
    else:
        raise TypeError("Unknown definition type.")

    formatted = start + ", ".join(args) + ")"
    if len(formatted) > 99:
        formatted = start + "\n    " + ",\n    ".join(args) + "\n)"
    return formatted
