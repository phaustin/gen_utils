#!/usr/bin/env python
"""
Terminate every process whose executable path contains SNIP.

Unlike killprocs, SNIP is matched only against the full path of the
running executable (e.g. /Users/me/miniforge3/bin/python3.12), not
against its arguments.  That makes it handy for stopping everything
launched from one installation or environment.  Each match is sent
SIGTERM; anything still running after 3 seconds is sent SIGKILL.

Matching ignores case on every platform.  On Windows, forward and back
slashes also count as the same, and there is no gentle SIGTERM: each match is stopped immediately (psutil's
terminate() and kill() both call TerminateProcess).

Processes whose command line contains "killjobs" or "elpy" are never
touched, and processes you are not allowed to inspect are skipped.

\b
Examples:
    killjobs miniforge3     # stop everything run from ~/miniforge3
    killjobs envs/work      # stop everything run from the "work" env
                            # (a back slash also works on Windows)
"""

from types import SimpleNamespace
from typing import Any

import click
import psutil

from .helper_funs import match_key


def on_terminate(proc: psutil.Process) -> None:
    print(f"process {proc} terminated with exit code {proc.returncode}")  # type: ignore[attr-defined]  # set by wait_procs


def kill_by_exe(snip: str) -> None:
    """Terminate every process whose executable path contains snip.

    See the module docstring for the matching rules.
    """
    keepit: dict[int, SimpleNamespace] = {}
    for proc in psutil.process_iter():
        try:
            keepit[proc.pid] = SimpleNamespace(
                time=proc.create_time(),
                name=proc.exe(),
                cmdline=proc.cmdline(),
                proc=proc,
            )
        except (
            psutil.ZombieProcess,
            psutil.AccessDenied,
            psutil.NoSuchProcess,
            FileNotFoundError,
        ):
            pass  # can't inspect this process; skip it
    print(f"in killjobs.py, looking for {snip}")
    #
    # don't kill this process or the emacs python parser
    #
    snip = match_key(snip)
    proclist: list[Any] = []
    for the_tup in keepit.values():
        cmd_key = match_key(" ".join(the_tup.cmdline))
        if (
            snip in match_key(the_tup.name)
            and "killjobs" not in cmd_key
            and "elpy" not in cmd_key
        ):
            proclist.append(the_tup)

    # a process can exit (or turn out to be off-limits) between being listed
    # above and being signalled here, so skip any that fail instead of crashing
    good_procs: list[psutil.Process] = []
    for item in proclist:
        try:
            item.proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        good_procs.append(item.proc)
        print("terminating: {}".format(" ".join(item.cmdline)))

    _gone, alive = psutil.wait_procs(good_procs, timeout=3, callback=on_terminate)

    for p in alive:
        try:
            p.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


@click.command(help=__doc__, context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("snip")
def main(snip: str) -> None:
    kill_by_exe(snip)


if __name__ == "__main__":
    main()
