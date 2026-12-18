"""The entry point for SCA2D. This file runs when you run `sca2d` in terminal"""

import os
import sys
import argparse
import json
from sca2d import Analyser
from sca2d.messages import (
    print_messages,
    count_messages,
    gitlab_summary,
    MESSAGES,
    CALL_CHECK_CODES,
)
from sca2d.docs import Documentation
from sca2d.interface import default_cache_dir


def _parse_ignore_arg(ignore_str):
    to_ignore = set(filter(None, ignore_str.split(",")))
    assert to_ignore.issubset(MESSAGES), (
        f"'--ignore' contains unknown message codes: {to_ignore - set(MESSAGES)}"
    )
    return sorted(to_ignore)


def _parse_library_ignore_arg(ignore_str):
    to_ignore = set(filter(None, ignore_str.split(",")))
    not_call_checks = to_ignore - set(CALL_CHECK_CODES)
    if not_call_checks:
        raise argparse.ArgumentTypeError(
            f"only call-check codes ({', '.join(CALL_CHECK_CODES)}) can be "
            f"ignored for library calls, not: {', '.join(sorted(not_call_checks))}"
        )
    return sorted(to_ignore)


def parse_args(cli_arguments=None):
    """
    This sets up the argument parsing using the argparse module. It will automatically
    create a help message describing all options. Run `sca2d -h` in your terminal to see
    this description.
    """
    parser = argparse.ArgumentParser(
        description="SCA2D - A static code analyser for OpenSCAD."
    )
    parser.add_argument(
        "paths",
        metavar="<file_or_dir_name>",
        type=str,
        nargs="+",
        help=(
            "The .scad files or directories to analyse. All are analysed in one "
            "run, so a library used by several files is parsed only once."
        ),
    )
    parser.add_argument(
        "--output-tree",
        help="Output the parse tree to <filename>.sca2d",
        action="store_true",
    )
    parser.add_argument(
        "--colour",
        help=(
            "Use colour when outputting the warning messages."
            "May not work as expected in all terminals."
        ),
        action="store_true",
    )
    parser.add_argument(
        "--docs", help=("Generate documentation after linting."), action="store_true"
    )
    parser.add_argument(
        "--project",
        type=str,
        default=None,
        help="Project title (used only when --docs is specified)",
    )
    parser.add_argument(
        "--verbose", help=("Put SCA2D into verbose mode."), action="store_true"
    )
    parser.add_argument(
        "--debug", help=("Also print SCA2D debug messages"), action="store_true"
    )
    parser.add_argument(
        "--gitlab-report",
        help=("Output a gitlab code quality report"),
        action="store_true",
    )
    parser.add_argument(
        "--ignore",
        type=_parse_ignore_arg,
        help=(
            "Comma-seperated list of message codes to ignore. "
            "Note that some messages cannot be ignored, for instance "
            "fatal syntax errors.  example: --ignore=W2010,W1003"
        ),
        default="",
    )
    parser.add_argument(
        "--cache-unlinted-interfaces",
        help=(
            "Read each used or included file through a cached interface stub "
            "(its signatures, without bodies) instead of parsing it in full "
            "on every run. Files named for analysis are still parsed in full. "
            f"Stubs are kept in {default_cache_dir()}."
        ),
        action="store_true",
    )
    parser.add_argument(
        "--library-ignore",
        type=_parse_library_ignore_arg,
        help=(
            "Comma-separated list of call-check codes "
            f"({', '.join(CALL_CHECK_CODES)}) to ignore when the module or "
            "function called is defined in a library file: one inside an "
            "OPENSCADPATH folder or an OpenSCAD library folder. Calls to your "
            "own code are still checked. example: --library-ignore=W3002,W3004"
        ),
        default="",
    )
    parser.add_argument(
        "--fail-on-warnings",
        help=(
            "Exit with status 1 if any warning is reported, not only on errors. "
            "Ignored codes do not count; info and deprecation messages never fail."
        ),
        action="store_true",
    )
    return parser.parse_args(cli_arguments)


def _run_on_file(filename, args, analyser):
    [parsed, all_messages] = analyser.analyse_file(
        filename,
        output_tree=args.output_tree,
        ignore_list=args.ignore,
        library_ignore_list=args.library_ignore,
    )
    print_messages(all_messages, filename, args.colour, args.debug)
    return [parsed, all_messages]


def _get_all_scad_files(dir_name):
    scad_files = []
    for root, _, files in os.walk(dir_name):
        for name in files:
            if name.endswith(".scad"):
                scad_filename = os.path.join(root, name)
                scad_files.append(scad_filename)
    return scad_files


def _run_on_dir(dir_name, args, analyser):
    parsed = True
    all_messages = []
    scad_files = _get_all_scad_files(dir_name)
    for scad_filename in scad_files:
        [file_parsed, file_messages] = analyser.analyse_file(
            scad_filename,
            output_tree=args.output_tree,
            ignore_list=args.ignore,
            library_ignore_list=args.library_ignore,
        )
        print_messages(file_messages, scad_filename, args.colour, args.debug)
        parsed = parsed and file_parsed
        all_messages += file_messages
    if args.docs:
        doc_messages = []
        if any(message.fatal for message in all_messages):
            print("Cannot continue to process documentation due to fatal error.")
        else:
            documentation = Documentation(analyser, scad_files, args)
            documentation.build()
            for im_to_generate in documentation.images:
                ident = im_to_generate[0]
                customisers = im_to_generate[1]
                success, msg = documentation.image_generator.create_image(
                    ident, customisers
                )
                if not success:
                    doc_messages.append(msg)
                    print_messages([msg], "EXAMPLE", args.colour, args.debug)
        all_messages += doc_messages
    return [parsed, all_messages]


def main(cli_arguments=None):
    """
    creates a sca2d analyser and then analyses the input file. Printing
    analysis to the screen
    """
    args = parse_args(cli_arguments)
    missing = [path for path in args.paths if not os.path.exists(path)]
    if missing:
        print(f"Cannot find file or directory: {', '.join(missing)}")
        sys.exit(-1)
    if args.docs and not (len(args.paths) == 1 and os.path.isdir(args.paths[0])):
        print("Can only generate docs when running on a single directory.")
        args.docs = False

    # One analyser for every path, so its parse cache is shared between them.
    if args.cache_unlinted_interfaces:
        cache_dir = default_cache_dir()
    else:
        cache_dir = None
    analyser = Analyser(verbose=args.verbose, interface_cache_dir=cache_dir)
    all_messages = []
    for path in args.paths:
        if os.path.isdir(path):
            [_, messages] = _run_on_dir(path, args, analyser)
        else:
            [_, messages] = _run_on_file(path, args, analyser)
        all_messages += messages

    message_summary = count_messages(all_messages)
    print(message_summary)

    if args.gitlab_report:
        with open("gl-code-quality-report.json", "w") as json_file:
            json.dump(gitlab_summary(all_messages), json_file)

    if (message_summary.fatal + message_summary.error) > 0:
        sys.exit(1)
    if args.fail_on_warnings and message_summary.warning > 0:
        print(f"Failing on {message_summary.warning} warning(s) (--fail-on-warnings).")
        sys.exit(1)


if __name__ == "__main__":
    main()
