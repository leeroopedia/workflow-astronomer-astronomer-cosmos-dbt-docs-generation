"""Tests for the validation utilities."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from src.utils.validation import validate_artifacts, validate_dbt_project


class TestValidateDbtProject:
    """Tests for validate_dbt_project."""

    def test_valid_project(self, tmp_path: Path) -> None:
        (tmp_path / "dbt_project.yml").write_text("name: test")
        assert validate_dbt_project(tmp_path) is True

    def test_missing_directory(self) -> None:
        with pytest.raises(FileNotFoundError, match="not found"):
            validate_dbt_project("/nonexistent/path")

    def test_missing_dbt_project_yml(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError, match="dbt_project.yml"):
            validate_dbt_project(tmp_path)


class TestValidateArtifacts:
    """Tests for validate_artifacts."""

    def test_valid_artifacts(self, tmp_path: Path) -> None:
        target = tmp_path / "target"
        target.mkdir()
        (target / "index.html").write_text("<html></html>")
        (target / "manifest.json").write_text("{}")
        (target / "catalog.json").write_text("{}")
        assert validate_artifacts(tmp_path) is True

    def test_missing_target_dir(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError, match="Target directory"):
            validate_artifacts(tmp_path)

    def test_missing_artifacts(self, tmp_path: Path) -> None:
        target = tmp_path / "target"
        target.mkdir()
        (target / "index.html").write_text("<html></html>")
        with pytest.raises(FileNotFoundError, match="Missing documentation"):
            validate_artifacts(tmp_path)
