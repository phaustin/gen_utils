import subprocess

import pytest
from click.testing import CliRunner

from gen_utils.utils import anaconda_packages as ap

# the layout printed by anaconda-client 1.17 (binstar_client/utils/pprint.py)
ROW = "     %-32s | %8s | %-12s | %-17s | %-15s | %-10s"
SHOW = "\n".join(
    [
        "Using Anaconda API: https://api.anaconda.org",
        "Username: eoas_ubc",
        "  +description: a | b | c | d | e | f",
        "Packages:",
        ROW % ("Name", "Version", "Access", "Package Types", "Platforms", "Builds"),
        ROW % ("-" * 32, "-" * 6, "-" * 12, "-" * 17, "-" * 15, "-" * 10),
        ROW % ("eoas_ubc/zeta", "1.0", "private", "Conda", "linux-64, noarch", "0"),
        ROW % ("eoas_ubc/gen_utils", "0.3.2", "public", "Conda", "noarch", "py_0"),
        " " * 42 + ": common utility scripts",
        ROW % ("eoas_ubc/empty", "None", "public", "[]", "[]", ""),
        "Organizations:",
        f"   + {'some_org':>25}",
    ]
)


@pytest.fixture
def fake_cli(monkeypatch):
    """Replace the anaconda program; returns a function to set its result."""
    calls = []

    def set_result(output, returncode=0):
        def run(cmd, **kwargs):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, returncode, stdout=output)

        monkeypatch.setattr(ap.shutil, "which", lambda name: name)
        monkeypatch.setattr(ap.subprocess, "run", run)
        return calls

    return set_result


def test_parse_show():
    assert ap.parse_show(SHOW, "eoas_ubc") == [
        ap.Package("empty", "", "public", "", "", ""),
        ap.Package(
            "gen_utils", "0.3.2", "public", "Conda", "noarch", "common utility scripts"
        ),
        ap.Package("zeta", "1.0", "private", "Conda", "linux-64, noarch", ""),
    ]


def test_cli_default_owner(fake_cli):
    calls = fake_cli(SHOW)
    result = CliRunner().invoke(ap.main, [])
    assert result.exit_code == 0, result.output
    assert calls == [["ana", "org", "show", "eoas_ubc"]]
    assert "gen_utils" in result.output
    assert "some_org" not in result.output
    assert "3 package(s) owned by eoas_ubc" in result.output


def test_cli_no_packages(fake_cli):
    fake_cli("Username: nobody\nNo packages found\n")
    result = CliRunner().invoke(ap.main, ["nobody"])
    assert result.exit_code == 0, result.output
    assert "0 package(s) owned by nobody" in result.output


def test_cli_reports_failure(fake_cli):
    fake_cli("[ERROR] User not found", returncode=1)
    result = CliRunner().invoke(ap.main, ["nobody"])
    assert result.exit_code == 1
    assert "User not found" in result.output


def test_unrecognized_output_is_an_error(fake_cli):
    fake_cli("something new")
    result = CliRunner().invoke(ap.main, [])
    assert result.exit_code == 1
    assert "something new" in result.output


def test_missing_program(monkeypatch):
    monkeypatch.setattr(ap.shutil, "which", lambda name: None)
    result = CliRunner().invoke(ap.main, [])
    assert result.exit_code == 1
    assert "anaconda-client" in result.output
