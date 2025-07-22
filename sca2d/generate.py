"""Create Images API documentation for OpenSCAD code.

Unlike the rest of SCA2D this requires openscad to be installed and on the path.
"""

import os
import subprocess
import re


def gen_image(code, ident, scad_source, source_dir, docs_dir):
    env = os.environ.copy()
    source_dir = os.path.abspath(source_dir)
    openscad_path = env.get("OPENSCADPATH", "")
    openscad_path = (
        source_dir + os.pathsep + openscad_path if openscad_path else source_dir
    )
    env["OPENSCADPATH"] = openscad_path

    examples_dir = os.path.join(docs_dir, "_examples")
    if not os.path.isdir(examples_dir):
        os.makedirs(examples_dir)

    assets_dir = os.path.join(docs_dir, "assets")
    if not os.path.isdir(assets_dir):
        os.makedirs(assets_dir)

    filename = re.sub(r"[^a-zA-Z0-9_]+", "--", scad_source + "--" + ident)
    filepath = os.path.join(examples_dir, filename)
    with open(filepath, "w", encoding="utf-8") as file_obj:
        file_obj.write(f"<use {scad_source}>\n\n")
        file_obj.write(code)

    subprocess.run(
        [
            "openscad",
            filepath,
        ],
        env=env,
        check=True,
    )
