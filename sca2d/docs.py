"""Create API documentation for OpenSCAD code."""

import os
import shutil

from lark.lexer import Token
from pygments import highlight
from pygments.lexers import get_lexer_by_name
from pygments.formatters import HtmlFormatter

from sca2d import utilities
from sca2d import scadclasses


class Documentation:
    def __init__(self, analyser, scad_files):
        self.analyser = analyser
        self.scad_files = scad_files
        self._out_dir = "scad_docs"
        self._scad_dir = os.path.join(self._out_dir, "scad")
        self._pygments_lexer = get_lexer_by_name("openscad")
        self._pygments_formatter = HtmlFormatter(cssclass="source")
        self._source_root = self._get_root()

    def build(self):
        self._prepare_dirs()
        self._create_docs()

    def _prepare_dirs(self):
        if os.path.isdir(self._scad_dir):
            shutil.rmtree(self._scad_dir)
        os.makedirs(self._scad_dir)

    def _create_docs(self):
        for scad_file in self.scad_files:
            out_path = self._get_scad_out_path(scad_file)
            scope = self.analyser.get_scope_from_file(scad_file)
            self._write_file_docs(scope, out_path)

    def _write_file_docs(self, scope, out_path):
        title = os.path.splitext(os.path.basename(out_path))[0]
        style = "<style>" + self._pygments_formatter.get_style_defs() + "</style>"
        with open(out_path, "w", encoding="utf-8") as html_file:
            html_file.write('<!DOCTYPE html><html lang="en">')
            html_file.write(f"<head><title>{title}</title>{style}</head>")
            html_file.write("<body>")
            html_file.write(f"<h1>{title}</h1>")
            if scope.docs is not None:
                html_file.write(f"<p>{scope.docs}</p>")
            for definition in scope.definitions:
                html_file.write(self._highlighted_definition(definition, scope))
                if definition.docs is not None:
                    html_file.write(f"<p>{definition.docs}</p>")
            html_file.write("</body></html>")

    def _highlighted_definition(self, definition, scope):
        as_text = format_def(definition, scope.scad_code)
        return highlight(as_text, self._pygments_lexer, self._pygments_formatter)

    def _get_scad_out_path(self, input_path):
        rel_path = os.path.relpath(input_path, self._source_root)
        out_rel_path = os.path.splitext(rel_path)[0] + ".html"
        return os.path.join(self._scad_dir, out_rel_path)

    def _get_root(self):
        split_files = [fpath.split(os.sep) for fpath in self.scad_files]
        for i, directory in enumerate(split_files[0]):
            if all([split_file[i] == directory for split_file in split_files]):
                if i == 0:
                    root = directory
                else:
                    root = os.path.join(root, directory)
            else:
                break
        return root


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
