"""Tests for the settings module."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from src.config.settings import DocsGenerationSettings, load_settings


class TestDocsGenerationSettings:
    """Tests for the DocsGenerationSettings dataclass."""

    def test_default_values(self) -> None:
        settings = DocsGenerationSettings()
        assert settings.cloud_provider == "s3"
        assert settings.install_deps is True
        assert settings.dag_id == "dbt_docs_generation"
        assert settings.schedule == "@daily"

    def test_invalid_cloud_provider(self) -> None:
        with pytest.raises(ValueError, match="cloud_provider must be one of"):
            DocsGenerationSettings(cloud_provider="dropbox")

    def test_valid_cloud_providers(self) -> None:
        for provider in ("s3", "gcs", "azure"):
            settings = DocsGenerationSettings(cloud_provider=provider)
            assert settings.cloud_provider == provider


class TestLoadSettings:
    """Tests for the load_settings function."""

    def test_load_from_yaml(self) -> None:
        config = {
            "cloud_provider": "gcs",
            "bucket_name": "test-bucket",
            "dag_id": "test_dag",
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config, f)
            f.flush()
            settings = load_settings(f.name)

        os.unlink(f.name)
        assert settings.cloud_provider == "gcs"
        assert settings.bucket_name == "test-bucket"
        assert settings.dag_id == "test_dag"

    def test_load_defaults_when_no_config(self) -> None:
        settings = load_settings("/nonexistent/path.yaml")
        assert settings.cloud_provider == "s3"
        assert settings.bucket_name == "dbt-docs"

    def test_env_var_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DBT_DOCS_CLOUD_PROVIDER", "azure")
        monkeypatch.setenv("DBT_DOCS_BUCKET_NAME", "env-bucket")
        settings = load_settings(None)
        assert settings.cloud_provider == "azure"
        assert settings.bucket_name == "env-bucket"

    def test_env_var_install_deps_bool(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DBT_DOCS_INSTALL_DEPS", "false")
        settings = load_settings(None)
        assert settings.install_deps is False
