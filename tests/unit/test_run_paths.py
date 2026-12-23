"""Unit tests for utils.run_paths: run_id, report folders, file names."""

import re
from datetime import datetime
from pathlib import Path

import pytest

from utils.run_paths import (
    build_run_paths,
    make_run_id,
    resolve_run_id,
    run_log_name,
    safe_file_name,
)

NOW = datetime(2026, 12, 22, 9, 5, 3)


def test_make_run_id_format():
    """RUN_YYYYmmdd_HHMMSS with zero-padded parts."""
    run_id = make_run_id(NOW)

    assert run_id == "RUN_20261222_090503"
    # Fixed width, so folder names sort chronologically.
    assert re.fullmatch(r"RUN_\d{8}_\d{6}", run_id)


@pytest.mark.parametrize("given", ["RUN_test", "DEV", "RUN_20200101_000000"])
def test_resolve_run_id_keeps_given(given):
    """A RUN_ID from outside (CI, Makefile, xdist controller) is used as is."""
    assert resolve_run_id(given, NOW) == given


@pytest.mark.parametrize("missing", [None, ""], ids=["none", "empty"])
def test_resolve_run_id_creates_new_when_missing(missing):
    # `RUN_ID= pytest` (empty) counts as not set.
    assert resolve_run_id(missing, NOW) == "RUN_20261222_090503"


def test_build_run_paths_structure():
    """reports/<run_id>/<profile>/{allure-results,logs,screenshots,traces}; names from args."""
    paths = build_run_paths(
        "reports",
        "RUN_20261222_090503",
        "firefox",
        logs="logs",
        screenshots="screenshots",
        allure_results="allure-results",
        traces="traces",
    )

    profile_dir = Path("reports/RUN_20261222_090503/firefox")
    assert paths.run_dir == Path("reports/RUN_20261222_090503")
    assert paths.profile_dir == profile_dir
    assert paths.allure_results == profile_dir / "allure-results"
    assert paths.logs == profile_dir / "logs"
    assert paths.screenshots == profile_dir / "screenshots"
    assert paths.traces == profile_dir / "traces"
    # The folders conftest creates: exactly these four.
    assert set(paths.all_dirs()) == {
        paths.allure_results,
        paths.logs,
        paths.screenshots,
        paths.traces,
    }


@pytest.mark.parametrize(
    ("worker", "expected"),
    [(None, "run.log"), ("gw0", "run_gw0.log")],
    ids=["single-process", "xdist-worker"],
)
def test_run_log_name(worker, expected):
    assert run_log_name(worker) == expected


def test_safe_file_name_with_params():
    """Path separators, '::' and '[a/b]' become '_': one flat, valid file name."""
    name = safe_file_name("tests/e2e/test_cart.py::test_add[a/b]")

    assert name == "tests_e2e_test_cart.py__test_add_a_b_"
    # No path separators or other unsafe characters left.
    assert re.fullmatch(r"[A-Za-z0-9._-]+", name)


def test_safe_file_name_adds_worker():
    # Worker suffix keeps names apart if xdist reruns the same nodeid elsewhere.
    assert (
        safe_file_name("tests/e2e/test_cart.py::test_add", "gw2")
        == "tests_e2e_test_cart.py__test_add__gw2"
    )


def test_same_test_name_in_different_files_differs():
    """Two `test_login` in different files must not overwrite each other's log."""
    a = safe_file_name("tests/e2e/test_auth.py::test_login")
    b = safe_file_name("tests/e2e/test_guest.py::test_login")

    assert a != b
