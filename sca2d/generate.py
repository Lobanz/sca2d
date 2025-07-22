"""Create Images API documentation for OpenSCAD code.

Unlike the rest of SCA2D this requires openscad to be installed and on the path.
"""

import os
import subprocess
import re


class ImageGenerator:
    def __init__(self, source_dir, docs_dir):
        self._docs_dir = docs_dir
        self._examples_dir = os.path.join(self._docs_dir, "_examples")
        self._assets_dir = os.path.join(self._docs_dir, "assets")

        self._env = os.environ.copy()
        self._source_dir = os.path.abspath(source_dir)
        openscad_path = self._env.get("OPENSCADPATH", "")
        openscad_path = (
            self._source_dir + os.pathsep + openscad_path
            if openscad_path
            else self._source_dir
        )
        self._env["OPENSCADPATH"] = openscad_path
        self._setup_directories()

    @property
    def assets_dir(self):
        """The directory assests are saved to for final documentation."""
        return self._assets_dir

    @property
    def examples_dir(self):
        """The directory where OpenSCAD example snippets are saved for processing."""
        return self._examples_dir

    def _setup_directories(self):
        """Create the directories for example source and images."""
        if not os.path.isdir(self._examples_dir):
            os.makedirs(self._examples_dir)

        if not os.path.isdir(self._assets_dir):
            os.makedirs(self._assets_dir)

    def gen_image_scad_file(self, code, ident, scad_source):
        """Generate a scad file for a docstring image.

        :param code: The scad code from the example in the docs.
        :param ident: An identifier for this example within the source file
        :param scad_source: The file where this example was defined.
        """

        source_wo_ext = os.path.splitext(scad_source)[0]
        file_ident = re.sub(r"[^a-zA-Z0-9_]+", "--", source_wo_ext + "--" + ident)
        filepath = self.ident_to_scad_path(file_ident)
        with open(filepath, "w", encoding="utf-8") as file_obj:
            file_obj.write(f"use <{scad_source}>\n\n")
            file_obj.write(code)
        return file_ident

    def ident_to_png_path(self, file_ident):
        return os.path.join(self._assets_dir, file_ident + ".png")

    def ident_to_scad_path(self, file_ident):
        return os.path.join(self._examples_dir, file_ident + ".scad")

    def create_image(self, file_ident):
        """Create a ping for the file with the given id."""
        scad_path = self.ident_to_scad_path(file_ident)
        png_path = self.ident_to_png_path(file_ident)

        cmd = ["openscad", "-o", png_path, scad_path]
        subprocess.run(cmd, env=self._env, check=True)
