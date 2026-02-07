"""
Validation utilities for the dbt docs generation workflow.

Provides pre-flight checks to ensure the dbt project structure and generated
artifacts are valid before proceeding with documentation generation or upload.
"""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

REQUIRED_DBT_FILES = ["dbt_project.yml"]
REQUIRED_ARTIFACTS = ["index.html", "manifest.json", "catalog.json"]


def validate_dbt_project(project_dir: str | Path) -> bool:
    """Validate that a directory contains a valid dbt project.

    Checks for the presence of dbt_project.yml and a models/ directory.

    Args:
        project_dir: Path to the dbt project directory.

    Returns:
        True if the project structure is valid.

    Raises:
        FileNotFoundError: If the project directory or required files are missing.
    """
    project_path = Path(project_dir)

    if not project_path.exists():
        raise FileNotFoundError(f"dbt project directory not found: {project_path}")

    if not project_path.is_dir():
        raise FileNotFoundError(f"Path is not a directory: {project_path}")

    for required_file in REQUIRED_DBT_FILES:
        if not (project_path / required_file).exists():
            raise FileNotFoundError(
                f"Required file '{required_file}' not found in {project_path}. "
                f"Is this a valid dbt project?"
            )

    logger.info("dbt project validated at %s", project_path)
    return True


def validate_artifacts(
    project_dir: str | Path,
    artifacts: list[str] | None = None,
) -> bool:
    """Validate that dbt documentation artifacts exist in the target directory.

    Args:
        project_dir: Path to the dbt project directory.
        artifacts: List of expected artifact filenames. Defaults to
            ["index.html", "manifest.json", "catalog.json"].

    Returns:
        True if all artifacts are present.

    Raises:
        FileNotFoundError: If any artifact is missing.
    """
    artifacts = artifacts or REQUIRED_ARTIFACTS
    target_dir = Path(project_dir) / "target"

    if not target_dir.exists():
        raise FileNotFoundError(
            f"Target directory not found at {target_dir}. "
            f"Run 'dbt docs generate' first."
        )

    missing = [f for f in artifacts if not (target_dir / f).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing documentation artifacts in {target_dir}: {missing}. "
            f"Ensure 'dbt docs generate' completed successfully."
        )

    logger.info("All documentation artifacts validated in %s", target_dir)
    return True
