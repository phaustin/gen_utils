#!/usr/bin/env python
"""
List all the packages an anaconda.org account owns.

Shows the name, latest version, access (public or private), type,
platforms and summary of every package owned by OWNER (default:
eoas_ubc).

The lookup is done by the Anaconda command line program, "ana" or
"anaconda" (from anaconda-client), using the account it is already
logged in to.  Private packages are listed only if that account can see
them: check it with "ana whoami".

\b
Examples:
    anaconda_packages            # everything owned by eoas_ubc
    anaconda_packages phaustin   # another account's packages
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Sequence
from typing import NamedTuple

import click

DEFAULT_OWNER = "eoas_ubc"


class Package(NamedTuple):
    name: str
    version: str
    access: str
    types: str
    platforms: str
    summary: str


HEADERS: tuple[str, ...] = (
    "NAME",
    "VERSION",
    "ACCESS",
    "TYPE",
    "PLATFORMS",
    "SUMMARY",
)


def run_show(owner: str) -> str:
    """Return the output of "ana org show OWNER" (or "anaconda org show OWNER")."""
    exe = shutil.which("ana") or shutil.which("anaconda")
    if exe is None:
        raise click.ClickException(
            "can't find 'ana' or 'anaconda' on the PATH; "
            "install one with: pixi global install anaconda-client"
        )
    # the listing is written through a logger to stderr, so read both streams
    result = subprocess.run(
        [exe, "org", "show", owner],
        check=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise click.ClickException(
            f"'{exe} org show {owner}' failed:\n{result.stdout.strip()}"
        )
    return result.stdout


def parse_show(output: str, owner: str) -> list[Package]:
    """
    Return the packages in the output of "ana org show OWNER", sorted by name.

    Each package is a line of "|" separated columns starting with
    owner/name, followed by a "   : summary" line if it has a summary.
    """
    prefix = f"{owner}/".lower()
    packages: list[Package] = []
    after_row = False
    for line in output.splitlines():
        fields = [field.strip() for field in line.split(" | ")]
        if len(fields) >= 5 and fields[0].lower().startswith(prefix):
            # an empty column is printed as [] or None
            name, version, access, types, platforms = (
                "" if field in ("[]", "None") else field for field in fields[:5]
            )
            name = name[len(prefix) :]
            packages.append(Package(name, version, access, types, platforms, ""))
            after_row = True
            continue
        if after_row and line.startswith(" ") and line.lstrip().startswith(": "):
            summary = line.lstrip()[2:].strip()
            packages[-1] = packages[-1]._replace(summary=summary)
        after_row = False
    if not packages and "No packages found" not in output:
        raise click.ClickException(
            f"can't find a package list for {owner} in:\n{output.strip()}"
        )
    return sorted(packages, key=lambda p: p.name.lower())


def format_table(packages: Sequence[Package]) -> str:
    """Return the packages as a column-aligned text table."""
    widths = [
        max([len(h)] + [len(p[i]) for p in packages]) for i, h in enumerate(HEADERS)
    ]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    lines: list[Sequence[str]] = [HEADERS, ["-" * w for w in widths], *packages]
    return "\n".join(fmt.format(*line).rstrip() for line in lines)


def list_packages(owner: str = DEFAULT_OWNER) -> list[Package]:
    """Print the table of packages owned by owner and return its rows."""
    packages = parse_show(run_show(owner), owner)
    print(format_table(packages))
    print(f"\n{len(packages)} package(s) owned by {owner}")
    return packages


@click.command(help=__doc__, context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("owner", default=DEFAULT_OWNER)
def main(owner: str) -> None:
    list_packages(owner)


if __name__ == "__main__":
    main()
