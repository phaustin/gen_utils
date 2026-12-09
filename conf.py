# Sphinx configuration for the gen_utils documentation.
# Pages are written in Markdown (MyST); API docs come from docstrings via autodoc;
# command-line tools are documented from their click commands by sphinx-click.
from importlib.metadata import version as _pkg_version

import click

# -- Project information -----------------------------------------------------
project = "gen_utils"
author = "Phil Austin"
copyright = "2024, Phil Austin"
release = _pkg_version("gen_utils")
version = release

# -- General configuration ---------------------------------------------------
extensions = [
    "myst_parser",
    "sphinx.ext.mathjax",
    "sphinx.ext.viewcode",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx_click",
]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}
root_doc = "index"
exclude_patterns = [
    "_build",
    ".pixi",
    "src",
    "tests",
    "recipe",
    "output",
    "docs",
    "README.md",
    "claude-*.md",
    "Thumbs.db",
    ".DS_Store",
    "*pytest*",
]

# MyST: $...$ / $$...$$ math, ::: fenced directives, auto anchors for headings
myst_enable_extensions = ["dollarmath", "amsmath", "colon_fence"]
myst_heading_anchors = 3

# autodoc / napoleon (docstrings are NumPy style)
autodoc_member_order = "bysource"
napoleon_numpy_docstring = True
napoleon_google_docstring = False

pygments_style = "sphinx"


def _point_cli_modules_to_commands(app, what, name, obj, options, lines):
    """A script's module docstring is also its --help text, which the
    Command-line tools page already shows; link there instead of repeating it."""
    if what == "module" and isinstance(getattr(obj, "main", None), click.Command):
        command = name.rsplit(".", 1)[-1]
        pointer = (
            f"Functions behind the ``{command}`` command;"
            " see :doc:`commands` for its usage."
        )
        lines[:] = [pointer]


def _escape_stars_in_help(app, ctx, lines):
    """Help text is plain text for --help, where * means a glob (e.g.
    courseware/*.md), never reST emphasis: escape it for Sphinx."""
    lines[:] = [line.replace("*", r"\*") for line in lines]


def setup(app):
    app.connect("autodoc-process-docstring", _point_cli_modules_to_commands)
    app.connect("sphinx-click-process-description", _escape_stars_in_help)


# -- HTML output -------------------------------------------------------------
html_theme = "sphinx_rtd_theme"
html_title = "gen_utils"
html_short_title = "gen_utils"
