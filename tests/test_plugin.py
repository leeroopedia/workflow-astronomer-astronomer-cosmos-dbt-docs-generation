"""Tests for the plugin hosting configuration."""

from __future__ import annotations

import pytest

from src.plugin.hosting import PluginConfig, get_plugin_config


class TestPluginConfig:
    """Tests for the PluginConfig dataclass."""

    def test_to_airflow_config(self) -> None:
        config = PluginConfig(
            dbt_docs_dir="s3://my-bucket/docs",
            dbt_docs_conn_id="aws_default",
        )
        result = config.to_airflow_config()
        assert result["dbt_docs_dir"] == "s3://my-bucket/docs"
        assert result["dbt_docs_conn_id"] == "aws_default"
        assert result["dbt_docs_index_file_name"] == "index.html"

    def test_to_airflow_config_no_conn_id(self) -> None:
        config = PluginConfig(dbt_docs_dir="/local/path")
        result = config.to_airflow_config()
        assert "dbt_docs_conn_id" not in result


class TestGetPluginConfig:
    """Tests for get_plugin_config."""

    def test_s3_config(self) -> None:
        config = get_plugin_config("s3", "my-bucket", "docs", "aws_default")
        assert config.dbt_docs_dir == "s3://my-bucket/docs"
        assert config.dbt_docs_conn_id == "aws_default"

    def test_gcs_config(self) -> None:
        config = get_plugin_config("gcs", "my-bucket", "docs")
        assert config.dbt_docs_dir == "gs://my-bucket/docs"

    def test_azure_config(self) -> None:
        config = get_plugin_config("azure", "my-container")
        assert config.dbt_docs_dir == "wasb://my-container"

    def test_unsupported_provider(self) -> None:
        with pytest.raises(ValueError, match="Unsupported cloud provider"):
            get_plugin_config("dropbox", "bucket")
