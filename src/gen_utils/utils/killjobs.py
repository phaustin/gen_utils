#!/usr/bin/env python
"""
Terminate every process whose executable path contains SNIP.

Unlike killprocs, SNIP is matched only against the full path of the
running executable (e.g. /Users/me/miniforge3/bin/python3.12), not
against its arguments.  That makes it handy for stopping everything
launched from one installation or environment.  Each match is sent
SIGTERM; anything still running after 3 seconds is sent SIGKILL.

On Windows, matching ignores case and treats / and \\ as the same, and
there is no gentle SIGTERM: each match is stopped immediately (psutil's
terminate() and kill() both call TerminateProcess).

Processes whose command line contains "killjobs" or "elpy" are never
touched, and processes you are not allowed to inspect are skipped.

Examples:
    killjobs miniforge3     # stop everything run from ~/miniforge3
    killjobs envs/work      # stop everything run from the "work" env
                            # (envs\\work also works on Windows)
"""
import psutil
from .helper_funs import make_tuple, match_key

import argparse
import textwrap
from typing import Any


def on_terminate(proc: psutil.Process) -> None:
    print("process {} terminated with exit code {}".format(
               proc, proc.returncode))  # type: ignore[attr-defined]  # set by wait_procs

def make_parser() -> argparse.ArgumentParser:
    linebreaks = argparse.RawTextHelpFormatter
    descrip = textwrap.dedent(globals()['__doc__'])
    parser = argparse.ArgumentParser(formatter_class=linebreaks,
                                     description=descrip)
    parser.add_argument('snip', type=str,
                        help='text to look for in the executable path')
    return parser


def main(args: list[str] | None = None) -> None:
    """
    args: optional -- if missing then args will be taken from command line
          or pass [h5_file] -- list with name of h5_file to open
    """
    parser = make_parser()
    opts = parser.parse_args(args)
    keepit: dict[int, Any] = {}
    keys = ['time', 'name', 'cmdline', 'proc']
    for proc in psutil.process_iter():
        try:
            the_dict = dict(zip(keys, (proc.create_time(), proc.exe(),
                                       proc.cmdline(), proc)))
            keepit[proc.pid] = make_tuple(the_dict)
        except (psutil.ZombieProcess, psutil.AccessDenied,
                psutil.NoSuchProcess, FileNotFoundError):
            pass  # can't inspect this process; skip it
    print('in killjobs.py, looking for {}'.format(opts.snip))
    #
    # don't kill this process or the emacs python parser
    #
    snip = match_key(opts.snip)
    proclist: list[Any] = []
    for the_tup in keepit.values():
        cmd_key = match_key(' '.join(the_tup.cmdline))
        if snip in match_key(the_tup.name) and \
           'killjobs' not in cmd_key and 'elpy' not in cmd_key:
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
        print('terminating: {}'.format(' '.join(item.cmdline)))

    gone, alive = psutil.wait_procs(good_procs, timeout=3, callback=on_terminate)

    for p in alive:
        try:
            p.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


if __name__ == "__main__":

    main()
    
