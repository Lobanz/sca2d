"""Create API documentation for OpenSCAD code."""

import os
import shutil
import posixpath

from lark.lexer import Token
from pygments import highlight
from pygments.lexers import get_lexer_by_name
from pygments.formatters import HtmlFormatter
from jinja2 import Environment, PackageLoader
from markdown import markdown

from sca2d import utilities
from sca2d import scadclasses

API_DIR = "api"


class Documentation:
    def __init__(self, analyser, scad_files, args):
        self.analyser = analyser
        self.scad_files = scad_files
        self.project_title = args.project
        self._out_dir = "scad_docs"
        self._api_dir = os.path.join(self._out_dir, API_DIR)
        self._pygments_lexer = get_lexer_by_name("openscad")
        self._pygments_formatter = HtmlFormatter(cssclass="source")
        self._pygments_inline_formatter = HtmlFormatter(cssclass="source", nowrap=True)
        self._source_root = self._get_root()
        self._jinja_env = Environment(loader=PackageLoader("sca2d"))
        self._md_ext = [
            "markdown.extensions.attr_list",
            "markdown.extensions.fenced_code",
        ]

    def build(self):
        self._prepare_dirs()
        self._create_docs()

    def _prepare_dirs(self):
        if os.path.isdir(self._api_dir):
            shutil.rmtree(self._api_dir)
        os.makedirs(self._api_dir)

    def _create_docs(self):
        template = self._jinja_env.get_template("index.html.jinja")
        file_title = "API Index"
        html = template.render(
            project_title=self.project_title,
            page_title=file_title,
            breakable_page_title=to_breakable_html(file_title),
            rel_root=".",
            doc_paths=self._all_files_rel_to_root(),
            style=self._pygments_formatter.get_style_defs(),
        )
        index_path = os.path.join(self._out_dir, "index.html")
        with open(index_path, "w", encoding="utf-8") as html_file:
            html_file.write(html)
        for scad_file in self.scad_files:
            scope = self.analyser.get_scope_from_file(scad_file)
            self._write_file_docs(scope, scad_file)

    def _write_file_docs(self, scope, scad_file):
        out_path = self._get_scad_out_path(scad_file)
        file_title = self._get_rel_path(scad_file)
        template = self._jinja_env.get_template("apidocs_page.html.jinja")
        rel_root, doc_paths = self._all_paths_rel_to(scad_file)
        html = template.render(
            project_title=self.project_title,
            page_title=file_title,
            breakable_page_title=to_breakable_html(file_title),
            rel_root=rel_root,
            doc_paths=doc_paths,
            style=self._pygments_formatter.get_style_defs(),
            file_docs=self._format_docs(scope.docs, for_file=True),
            definitions=self._definition_data(scope),
        )
        dir_path = os.path.dirname(out_path)
        if not os.path.isdir(dir_path):
            os.makedirs(dir_path)
        with open(out_path, "w", encoding="utf-8") as html_file:
            html_file.write(html)

    def _definition_data(self, scope):
        definition_data = []
        for definition in scope.definitions:
            definition_data.append(
                {
                    "id": definition.name,
                    "breakable_id": to_breakable_html(definition.name),
                    "signature": self._highlighted_definition(definition, scope),
                    "docs": self._format_docs(definition.docs),
                    "source": self._highlighted_source(definition, scope),
                }
            )
        return definition_data

    def _format_docs(self, docs, for_file=False):
        if docs is None:
            return ""
        if not for_file:
            docs = self._replace_param_defs(docs)
            docs = self._replace_returns(docs)
            docs = self._replace_asserts(docs)

        docs = self._replace_scad_blocks(docs)
        return markdown(docs, extensions=self._md_ext)

    def _replace_param_defs(self, docs):
        matches = utilities.PARAM_REGEX.findall(docs)
        for match in matches:
            # strip out trailing new lines
            initial_str = match[0].rstrip()
            arg = match[1]
            arg_info = remove_following_indentation(match[2])
            # Add variable back to the markdown in a named HTML span
            arg_md = f'<span class="arg-name">{arg}:</span>{arg_info}'
            arg_html = markdown(arg_md, extensions=self._md_ext)
            def_html = f'<div class="arg-definition">{arg_html}</div>'
            docs = docs.replace(initial_str, def_html)
        return docs

    def _replace_returns(self, docs):
        matches = utilities.RETURN_REGEX.findall(docs)
        # There should only be one. SCA2D should warn if more, but will process all
        for match in matches:
            # strip out trailing new lines
            initial_str = match[0].rstrip()
            return_info = remove_following_indentation(match[1])
            # Add variable back to the markdown in a named HTML span
            arg_md = f'<span class="return-heading">Returns:</span>{return_info}'
            arg_html = markdown(arg_md, extensions=self._md_ext)
            def_html = f'<div class="return-info">{arg_html}</div>'
            docs = docs.replace(initial_str, def_html)
        return docs

    def _replace_asserts(self, docs):
        matches = utilities.ASSERT_REGEX.findall(docs)
        for match in matches:
            # strip out trailing new lines
            initial_str = match[0].rstrip()
            assertion = highlight(
                match[1], self._pygments_lexer, self._pygments_inline_formatter
            )
            return_info = remove_following_indentation(match[2])
            # Add variable back to the markdown in a named HTML span
            arg_md = f'<span class="assert-heading">assert <span class="source">({assertion})</span>:</span>{return_info}'
            arg_html = markdown(arg_md, extensions=self._md_ext)
            def_html = f'<div class="assert-info">{arg_html}</div>'
            docs = docs.replace(initial_str, def_html)
        return docs

    def _replace_scad_blocks(self, docs):
        matches = utilities.SCAD_BLOCK_REGEX.findall(docs)
        for match in matches:
            html_scad = highlight(
                match[1], self._pygments_lexer, self._pygments_formatter
            )
            docs = docs.replace(match[0], html_scad)
        return docs

    def _highlighted_definition(self, definition, scope):
        as_text = format_def(definition, scope.scad_code)
        return highlight(as_text, self._pygments_lexer, self._pygments_formatter)

    def _highlighted_source(self, definition, scope):
        as_text = utilities.get_text_from_tree(scope.scad_code, definition.tree)
        return highlight(as_text, self._pygments_lexer, self._pygments_formatter)

    def _get_rel_path(self, input_path):
        return os.path.relpath(input_path, self._source_root)

    def _get_scad_out_path(self, input_path):
        rel_path = os.path.relpath(input_path, self._source_root)
        out_rel_path = os.path.splitext(rel_path)[0] + ".html"
        return os.path.join(self._api_dir, out_rel_path)

    def _all_paths_rel_to(self, input_path):
        """Return posixpaths for URL use from the input page."""
        dir_path = os.path.dirname(input_path)
        # Relative path to the api dir from this file.
        api_root = posixpath.normpath(os.path.relpath(self._source_root, dir_path))
        rel_root = posixpath.normpath(posixpath.join(api_root, ".."))
        files = []
        for scad_file in self.scad_files:
            html_file = os.path.splitext(scad_file)[0] + ".html"
            rel_html_file = os.path.relpath(html_file, dir_path)
            ident = self._get_rel_path(scad_file)
            files.append(
                {
                    "id": ident,
                    "breakable_id": to_breakable_html(ident),
                    "url": posixpath.normpath(rel_html_file),
                }
            )
        return rel_root, files

    def _all_files_rel_to_root(self):
        """Return posixpaths for URL use from the root docs dir."""
        files = []
        for scad_file in self.scad_files:
            html_file = os.path.splitext(scad_file)[0] + ".html"
            rel_html_file = os.path.join(
                ".", API_DIR, os.path.relpath(html_file, self._source_root)
            )
            ident = self._get_rel_path(scad_file)
            files.append(
                {
                    "id": ident,
                    "breakable_id": to_breakable_html(ident),
                    "url": posixpath.normpath(rel_html_file),
                }
            )
        return files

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


def remove_following_indentation(md):
    """Remove indentations on lines following the first.

    For parameter docstrings all lines after the first are empty or start with 4 spaces.
    Remove these spaces so it can be parsed as markdown.
    """
    lines = md.split("\n")
    for i, line in enumerate(lines):
        if i == 0:
            continue
        if line.startswith("    "):
            lines[i] = line[4:]
    return "\n".join(lines)


def to_breakable_html(string):
    """Return a string that has <wbr> tags after every underscore, hyphen and /."""
    return string.replace("_", "_<wbr>").replace("-", "-<wbr>").replace("/", "/<wbr>")
