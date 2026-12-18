# SCA2D - Static Code Analysis for SCAD

> **This is a fork.** SCA2D is by Julian Stirling and contributors, developed
> at <https://gitlab.com/bath_open_instrumentation_group/sca2d> (Bath Open
> Instrumentation Group on GitLab). All credit for SCA2D belongs there. This
> copy is modified from upstream `master` at c99563a, with changes made since
> 2026-12-18 so SCA2D works on current OpenSCAD development snapshots and on
> BOSL2. Each change is on its own branch, has an issue in this repository,
> and is meant to go upstream. The fork is maintained for a private project's
> needs, without promises of support. [FORK.md](FORK.md) explains how it is
> kept. Like upstream, it is licensed under the GNU GPL v3
> ([LICENSE](LICENSE)). The rest of this README is upstream's, plus notes on
> the options the fork adds.

![](identity/SCA2D.png){width=50%}

This is a linter for OpenSCAD. The focus is to properly lex the `.scad` files so that we can test for dangerous code like redefining variable from other scopes.

SCA2D has been used for a few years now by the OpenFlexure Microscope project, but may have issue with projects that use different conventions.

It can:

* Parse any `.scad` file. We don't yet do extensive testing. Please raise an issue if you find a parsing error in SCA2D.
* Parse included and used `.scad` files and checking variable, function, and module usage in different scopes.
* Report for a number of code errors, code style issues, and some whitespace issues.

SCA2D is also experimenting with creating documentation while linting.

## How to install

If you have Python 3.6 or later installed on your machine (and on the PATH) you can install SCA2D from PyPi by running the following command from a terminal

    pip install sca2d

to upgrade your current versions of SCA2D run:

    pip install sca2d --upgrade

You can check that SCA2D is installed by running the following:

    sca2d -h

you should see a help screen.

### Install issues

If you have problems with installation possible problems include:

* You may need to run `pip3` instead of `pip`
* Python may not be on the PATH, this often happens in Windows depending on how python was installed

## How to run

To analyse a `.scad` file run:

    sca2d filename.scad

This will print any code messages to the screen.

To analyse all `.scad` files in a directory run:

    sca2d dir_path

This will also print any code messages to the screen.

Several files and directories can be analysed in one run:

    sca2d lib parts/bracket.scad config/print.scad

Libraries they share, such as BOSL2, are parsed once for the whole run rather
than once per file, so this is much faster than running SCA2D on each file in
turn.

**To also generate documentation run.**

    sca2d --docs dir_path.

Additionally the `--project` option can be used to set a project name for the documentation.

**To lint faster against large libraries**, such as BOSL2, run:

    sca2d --cache-unlinted-interfaces dir_path

SCA2D reads every file you `use` or `include`, to know what it defines, but reports nothing from inside it. With this option it reads such a file through an *interface stub*: a small OpenSCAD file holding the file's `use` and `include` lines, variable names and module and function signatures, without their bodies. Stubs are made on the first run and kept in your user cache folder (`~/.cache/sca2d/interfaces` on Linux, following `XDG_CACHE_HOME`; `~/Library/Caches/sca2d/interfaces` on macOS; `%LOCALAPPDATA%\sca2d\Cache\interfaces` on Windows). A stub records the content, SCA2D version and grammar it was made from, and is only used while they still match, so editing a library or upgrading SCA2D never gives stale results. The files you name for analysis are always analysed in full. The findings are the same with and without the option. The folder can be deleted at any time.

**To check calls into libraries with different conventions.** SCA2D treats a parameter without a default as required and reports a call that leaves it out (W3002, W3004). Some libraries, BOSL2 among them, leave many parameters without defaults on purpose and treat them as optional. To skip chosen call checks only for calls to modules and functions defined in library files, run:

    sca2d --library-ignore=W3002,W3004 dir_path

A library file is one inside an `OPENSCADPATH` folder or an OpenSCAD library folder. That is decided by where the file is, so a library's files that include each other by relative path all count. Calls to your own code are still checked in full, and so are the other call checks on library calls, such as a misspelled keyword (W3003). Only the call-check codes W3001 to W3005 can be listed.

**To fail on warnings as well as errors**, for example in a CI gate, run:

    sca2d --fail-on-warnings dir_path

SCA2D exits with status 1 when it reports an error. With this option it also exits with status 1 when it reports a warning. Codes left out with `--ignore` or `--library-ignore` do not count, and info and deprecation messages never fail the run.

If you wish to inspect the parse tree that SCA2D generates and then uses you can instead run:

    sca2d --output-tree filename.scad

the tree will be printed into a file called `filename.sca2d`.


### SCA2D Docstring Conventions for OpenSCAD

To enable automatic documentation parsing and example image generation, SCA2D defines a simple docstring format for OpenSCAD code. These conventions are enforced and utilised by the SCA2D documentation tooling.

- Use `/* */`-style C comments for docstrings.
- Do **not** include leading `*`s on each line.
- Document parameters using Python-style directives (without indentation):
  - `:param arg1: Description of the argument`
  - `:return:` or `:returns:` to describe return values
  - `:assert condition:` to describe assertions or expected conditions (in place of `:raises:`)
- Multiline descriptions (for `:param`, `:return:`, or `:assert`) should indent subsequent lines by **4 spaces**.
- All other content is treated as **Markdown**.
- Use fenced code blocks (` ``` `) for examples or inline code.

#### Docstring Example

```scad
/* Create a box with optional bevelled edges.

    :param size: A 2D vector specifying the width and height
    :param bevel: Optional bevel radius (default 0)

    :return: A 2D shape representing the box
*/
module box(size, bevel = 0) {
    // ...
}
```

#### Rendering images for examples

To include a rendered image of an example use a fenced code block that begins with ` ```example `. This blocks trigger automatic image generation as part of the documentation build.

Customisation is currently fairly limited.

* To set the camera angle use the special scad variables (`$vpt`, `$vpr`, and `$vpd`) in your example.
* By default preview mode is used to use render mode add the word `render` after `example`: ` ```example render`
* By images have the axes showing, add `no-axes` after `example` to suppress rendering axes: ` ```example no-axes`

#### Other Options for Documenting OpenSCAD

Projects like [`openscad_docsgen`](https://https://github.com/BelfrySCAD/openscad_docsgen) also generate OpenSCAD docs. 

We did consider following the same conventions, however, because `openscad_docsgen` does not parse the SCAD code, their conventions include a lot of repetition of information found in the code (such as function/module signatures). The format also contains a fairly rigid structure to the documentation, prevent simply adding docs as you go to specific functions.

The SCA2D approach is to parse the SCAD source first, to automatically create module and function signatures, so documentation can focus purely on usage, behaviour, and intent. This avoids redundancy, reduces maintenance overhead, and allows for lightweight Markdown-based docstrings that feel familiar to developers coming from Python or similar languages.

At the time of writing `openscad_docsgen` is more mature than SCA2D's documentation tooling, and has more options for generating example images.


## How to get involved with SCA2D

The best way to get involved is to find bugs and then [open an issue](https://gitlab.com/bath_open_instrumentation_group/sca2d/-/issues). You could also make changes and open a merge request.
