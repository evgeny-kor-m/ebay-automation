"""run_id and report paths: reports/<run_id>/<profile>/{allure-results,logs,screenshots,traces}.

Pure functions: no os.environ reads, no folder creation. The caller (conftest)
passes in the env values and config names and creates the folders.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

RUN_ID_FORMAT = "RUN_%Y%m%d_%H%M%S"
# Anything outside this set is replaced with "_" in file names
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]")


@dataclass(frozen=True)
class RunPaths:
    """All folders of one run for one profile."""

    run_dir: Path  # reports/<run_id>
    profile_dir: Path  # reports/<run_id>/<profile>
    allure_results: Path
    logs: Path
    screenshots: Path
    traces: Path  # trace.zip of failed tests only

    def all_dirs(self) -> tuple[Path, ...]:
        """Folders to create before the run."""
        return (self.allure_results, self.logs, self.screenshots, self.traces)


def make_run_id(now: datetime) -> str:
    """New run id from the start time, e.g. RUN_20261222_115803."""
    return now.strftime(RUN_ID_FORMAT)


def resolve_run_id(existing: str | None, now: datetime) -> str:
    """Use a run id given from outside (CI, Makefile, xdist controller) as is, else make one."""
    return existing or make_run_id(now)


def build_run_paths(
    base_dir: str | Path,
    run_id: str,
    profile: str,
    *,
    logs: str,
    screenshots: str,
    allure_results: str,
    traces: str,
) -> RunPaths:
    """Paths for reports/<run_id>/<profile>/...; subfolder names come from config Paths."""
    profile_dir = Path(base_dir) / run_id / profile
    return RunPaths(
        run_dir=Path(base_dir) / run_id,
        profile_dir=profile_dir,
        allure_results=profile_dir / allure_results,
        logs=profile_dir / logs,
        screenshots=profile_dir / screenshots,
        traces=profile_dir / traces,
    )


def run_log_name(worker: str | None) -> str:
    """Main log file name: run.log on the controller / single process, run_gw0.log on a worker."""
    return f"run_{worker}.log" if worker else "run.log"


def safe_file_name(nodeid: str, worker: str | None = None) -> str:
    """File-safe name from a pytest nodeid (+ xdist worker id), without extension.

    The full nodeid (path + test name + params) keeps names unique across files:
    "tests/e2e/test_a.py::test_x[a/b]" -> "tests_e2e_test_a.py__test_x_a_b_".
    """
    name = _UNSAFE_CHARS.sub("_", nodeid)
    return f"{name}__{worker}" if worker else name
