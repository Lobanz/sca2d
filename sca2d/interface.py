"""
Interface stubs: OpenSCAD files holding only what other files can see of a file.

A stub keeps a file's use and include lines, its top-level variable names, and
its module and function signatures, with every body and value removed. When a
file is used or included but not linted, SCA2D needs only this, so reading a
stub instead of the file skips parsing the file's bodies. A stub is valid
OpenSCAD. Its first line is a header naming the file it describes and the
content, SCA2D version and grammar it was made from; a stub whose header does
not match is not used.
"""

import functools
import hashlib
import importlib.metadata
import os
import re
import sys
import tempfile

# The stub format. Bump it whenever make_stub's output changes, even within one
# SCA2D version: a stub is reused while its version, grammar and format match.
STUB_FORMAT = 1

_HEADER = re.compile(
    r"^// sca2d-interface v(?P<format>\d+)"
    r" sha256=(?P<sha256>[0-9a-f]{64})"
    r" sca2d=(?P<sca2d>\S+)"
    r" grammar=(?P<grammar>[0-9a-f]{64})"
    r" source=(?P<source>.+)$"
)

# Defaults that parse to a tree with no tokens, so have no source position.
_KEYWORD_DEFAULTS = ("undef", "true", "false")

_GRAMMAR_FILE = os.path.join(os.path.dirname(__file__), "lark", "scad.lark")


def content_hash(scad_code):
    """The SHA-256 of a file's text, identifying the content a stub describes."""
    return hashlib.sha256(scad_code.encode("utf-8")).hexdigest()


@functools.lru_cache(maxsize=None)
def grammar_hash():
    """The SHA-256 of SCA2D's grammar. A stub made with another grammar is not used."""
    with open(_GRAMMAR_FILE, "rb") as grammar_file:
        return hashlib.sha256(grammar_file.read()).hexdigest()


@functools.lru_cache(maxsize=None)
def sca2d_version():
    """The installed SCA2D version. A stub made by another version is not used."""
    try:
        return importlib.metadata.version("sca2d")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


def make_header(source_path, scad_code):
    """The first line of the stub for `source_path`, whose text is `scad_code`."""
    return (
        f"// sca2d-interface v{STUB_FORMAT}"
        f" sha256={content_hash(scad_code)}"
        f" sca2d={sca2d_version()}"
        f" grammar={grammar_hash()}"
        f" source={os.path.abspath(source_path)}"
    )


def read_header(stub_text):
    """
    The fields of a stub's header line as a dict (format, sha256, sca2d,
    grammar, source), or None if `stub_text` does not start with one.
    """
    first_line = stub_text.split("\n", 1)[0]
    match = _HEADER.match(first_line)
    if match is None:
        return None
    return match.groupdict()


def is_current(stub_text, scad_code):
    """
    True if `stub_text` is a stub of exactly `scad_code`, made by this SCA2D
    version with this grammar and stub format.
    """
    header = read_header(stub_text)
    return (
        header is not None
        and header["format"] == str(STUB_FORMAT)
        and header["sha256"] == content_hash(scad_code)
        and header["sca2d"] == sca2d_version()
        and header["grammar"] == grammar_hash()
    )


def make_stub(scope):
    """
    The interface stub for a parsed file, from its OuterScope.

    Definitions keep source order within their kind, which is all SCA2D relies
    on: a file's uses, includes, variables, modules and functions are each
    gathered as a group. Default values keep their source text, so a stub
    reads as an API listing; everything else is replaced by undef or {}.
    Raises ValueError if a default value has no source position.
    """
    lines = [make_header(scope.filename, scope.scad_code)]
    lines += [f"use <{statement.filename}>" for statement in scope.used_files]
    lines += [f"include <{statement.filename}>" for statement in scope.included_files]
    lines += [f"{var.name} = undef;" for var in scope.assigned_vars]
    for module in scope.defined_modules:
        params = _params(module, scope.scad_code)
        lines.append(f"module {module.name}({params}) {{}}")
    for function in scope.defined_functions:
        params = _params(function, scope.scad_code)
        lines.append(f"function {function.name}({params}) = undef;")
    return "\n".join(lines) + "\n"


def _params(definition, scad_code):
    params = []
    for arg in definition.arguments:
        if arg.is_kwarg:
            params.append(f"{arg.name} = {_default_text(arg.default, scad_code)}")
        else:
            params.append(arg.name)
    return ", ".join(params)


def _default_text(default, scad_code):
    if default.data in _KEYWORD_DEFAULTS:
        return default.data
    if default.meta.empty:
        # Replacing it with anything else would change the interface.
        raise ValueError(f"No source position for a `{default.data}` default value")
    return scad_code[default.meta.start_pos : default.meta.end_pos]


def default_cache_dir():
    """The folder SCA2D keeps interface stubs in, following the platform's convention."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local")
        return os.path.join(base, "sca2d", "Cache", "interfaces")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Caches/sca2d/interfaces")
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "sca2d", "interfaces")


class InterfaceCache:
    """
    A folder of interface stubs, one for each source file, content, SCA2D
    version and grammar. A stub is only used if its header matches the file as
    it is now, so a changed file or a new SCA2D is never served a stale stub.
    """

    def __init__(self, cache_dir):
        self.cache_dir = cache_dir

    def _path(self, source_path, scad_code):
        key = "\0".join(
            [
                str(STUB_FORMAT),
                sca2d_version(),
                grammar_hash(),
                os.path.abspath(source_path),
                content_hash(scad_code),
            ]
        )
        name = hashlib.sha256(key.encode("utf-8")).hexdigest() + ".scad"
        return os.path.join(self.cache_dir, name)

    def get(self, source_path, scad_code):
        """The cached stub of `source_path` with text `scad_code`, or None."""
        try:
            with open(self._path(source_path, scad_code), encoding="utf-8") as stub:
                stub_text = stub.read()
        except OSError:
            return None
        header = read_header(stub_text)
        if not is_current(stub_text, scad_code):
            return None
        if header["source"] != os.path.abspath(source_path):
            return None
        return stub_text

    def put(self, source_path, scad_code, stub_text):
        """
        Store a stub. The write is atomic, so a reader never sees half a stub.
        Raises OSError if the cache folder cannot be written.
        """
        os.makedirs(self.cache_dir, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=self.cache_dir,
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_file.write(stub_text)
        os.replace(tmp_file.name, self._path(source_path, scad_code))
