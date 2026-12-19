#!/usr/bin/env python
"""
Terminate every process whose command line contains SNIP.

SNIP is matched as a plain substring against the full command line
(program plus arguments, joined with spaces), so it can match a script
name or an argument as well as the program itself.  Each match is sent
SIGTERM; anything still running after 3 seconds is sent SIGKILL.

Matching ignores case on every platform.  On Windows, forward and back
slashes also count as the same, and there is no gentle SIGTERM: each match is stopped immediately (psutil's
terminate() and kill() both call TerminateProcess).

Processes whose command line contains "killprocs" or "elpy" are never
touched, and processes you are not allowed to inspect are skipped.

\b
Examples:
    killprocs jupyter       # stop all jupyter servers and kernels
    killprocs my_model.py   # stop runs of a particular script
    killprocs python        # stop every python process (careful!)
"""

from types import SimpleNamespace
from typing import Any

import click
import psutil

from .helper_funs import match_key


def on_terminate(proc: psutil.Process) -> None:
    print(f"process {proc} terminated with exit code {proc.returncode}")  # type: ignore[attr-defined]  # set by wait_procs


def kill_by_cmdline(snip: str) -> None:
    """Terminate every process whose command line contains snip.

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
        except (psutil.ZombieProcess, psutil.AccessDenied, psutil.NoSuchProcess):
            pass
        except FileNotFoundError:
            pass
    print(f"in killprocs, looking for {snip}")
    #
    # don't kill this process or the emacs python parser
    #
    snip = match_key(snip)
    proclist: list[Any] = []
    cmdlist: list[str] = []
    for the_tup in keepit.values():
        string_cmd = " ".join(the_tup.cmdline)
        key = match_key(string_cmd)
        if snip in key and "killprocs" not in key and "elpy" not in key:
            proclist.append(the_tup)
            cmdlist.append(string_cmd)

    # a process can exit (or turn out to be off-limits) between being listed
    # above and being signalled here, so skip any that fail instead of crashing
    good_procs: list[psutil.Process] = []
    for the_tup, the_cmd in zip(proclist, cmdlist):
        try:
            the_tup.proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        good_procs.append(the_tup.proc)
        print(f"terminating: {the_cmd}")

    _gone, alive = psutil.wait_procs(good_procs, timeout=3, callback=on_terminate)

    for p in alive:
        try:
            p.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


@click.command(help=__doc__, context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("snip")
def main(snip: str) -> None:
    kill_by_cmdline(snip)


if __name__ == "__main__":
    main()
