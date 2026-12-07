import os
from collections import namedtuple
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np
import numpy.typing as npt


def match_key(text: str) -> str:
    """Normalise text for the substring matching done by killprocs/killjobs.

    On Windows, file names are case-insensitive and accept / or \\, so
    lower-case the text and turn / into \\ (os.path.normcase).  On Linux
    and macOS the text is returned unchanged.
    """
    return os.path.normcase(text)


def formatvar(fmtstring: str = "{:5.2f}") -> Callable[[float], str]:
    """
    given a formatting string, return a closure that
    takes a single number and returns a string created
    using that format

    Parameters
    ----------

    fmtstring (optional): str
       desired format for numeric variable

    Returns
    -------


    """

    def s(the_num: float) -> str:
        out = fmtstring.format(the_num)
        return out

    return s


def test_scalar(*args: object) -> bool:
    """
    return true if every argument is a scalar

    parameters
    ==========

    args : list of arguments
           any number of comma-separated vector/scalar arguments

    Returns
    =======

    isscalar: bool
           true if every argument is type np.scalar
    """
    isscalar = True
    for item in args:
        isscalar = isscalar & np.isscalar(item)
    return isscalar


def make_tuple(in_dict: Mapping[str, Any], tupname: str = "values") -> Any:
    """
    make a named tuple from a dictionary

    Parameters
    ==========

    in_dict: dictionary
         Any python object with key/value pairs

    tupname: string
         optional name for the new namedtuple type

    Returns
    =======

    the_tup: namedtuple
          named tuple with keys as attributes
    """
    the_tup = namedtuple(tupname, in_dict.keys())
    the_tup = the_tup(**in_dict)
    return the_tup


def find_centers(x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """
    return a vector of bin centers given the bin edges

    Parameters
    ==========

    x: numpy 1-d vector
       vector of edges of bins

    Returns
    =======
    center: numpy 1-d vector
       vector of centers of bins

    """
    center = (x[1:] + x[:-1]) / 2.0
    return center


def nudge(Vec: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    """

    Returns an array with the same entires as Vec (1D array), except
    all entries that are equal (within a tolerance) are "nudged" (one of the
    entires is increased by a percentage).

    Tests
    - - - -
    >>> p = np.array([1.,1.,2.,3.,3.,4.])
    >>> pnew = nudge(p)
    >>> ptest = np.array([1, 1.001, 2, 3, 3.003, 4])
    >>> bool(np.all(abs(ptest - pnew) < 1.e-8))
    True

    The input is not modified, and a repeat at the start is nudged:

    >>> p
    array([1., 1., 2., 3., 3., 4.])
    >>> nudge(np.array([1., 1., 2.]))
    array([1.   , 1.001, 2.   ])

    """

    newVec = Vec.copy()
    (hit,) = np.where(np.abs(np.diff(Vec)) < 1.0e-8)
    newVec[hit + 1] = Vec[hit] + 1.0e-3 * Vec[hit]
    return newVec


def _test() -> None:
    import doctest

    doctest.testmod()


if __name__ == "__main__":
    _test()
