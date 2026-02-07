"""
Airflow plugin configuration for hosting dbt documentation.

The Cosmos Airflow plugin serves dbt documentation through the Airflow UI.
This module provides helpers to generate the correct Airflow configuration
for the plugin to locate and serve the uploaded documentation artifacts.

The plugin supports both Airflow 2.x (Flask/AppBuilder) and Airflow 3.x
(FastAPI) and auto-detects the storage type from the configured path.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

# Supported storage types for the Cosmos plugin
STORAGE_TYPES = {"s3", "gcs", "azure", "local", "http"}


@dataclass
class PluginConfig:
    """Configuration for the Cosmos dbt docs Airflow plugin.

    These values map to Airflow configuration entries under the [cosmos] section.

    Attributes:
        dbt_docs_dir: Path to the documentation artifacts. Can be a cloud
            storage URI (e.g., "s3://bucket/dbt-docs") or a local path.
        dbt_docs_conn_id: Airflow connection ID for reading docs from
            cloud storage. Must match the connection used for uploading.
        dbt_docs_index_file_name: Name of the index file (default: "index.html").
    """

    dbt_docs_dir: str
    dbt_docs_conn_id: str | None = None
    dbt_docs_index_file_name: str = "index.html"

    def to_airflow_config(self) -> dict[str, str]:
        """Convert to Airflow configuration entries for the [cosmos] section.

        Returns:
            Dictionary of Airflow config key-value pairs.

        Example:
            >>> config = PluginConfig(
            ...     dbt_docs_dir="s3://my-bucket/dbt-docs",
            ...     dbt_docs_conn_id="aws_default",
            ... )
            >>> config.to_airflow_config()
            {'dbt_docs_dir': 's3://my-bucket/dbt-docs', 'dbt_docs_conn_id': 'aws_default', 'dbt_docs_index_file_name': 'index.html'}
        """
        cfg: dict[str, str] = {
            "dbt_docs_dir": self.dbt_docs_dir,
            "dbt_docs_index_file_name": self.dbt_docs_index_file_name,
        }
        if self.dbt_docs_conn_id:
            cfg["dbt_docs_conn_id"] = self.dbt_docs_conn_id
        return cfg


def get_plugin_config(
    cloud_provider: str,
    bucket_name: str,
    folder_dir: str | None = None,
    connection_id: str | None = None,
) -> PluginConfig:
    """Generate plugin configuration from cloud storage details.

    Constructs the correct cloud storage URI based on the provider and
    returns a PluginConfig that can be used to configure the Cosmos
    Airflow plugin.

    Args:
        cloud_provider: Cloud provider ("s3", "gcs", or "azure").
        bucket_name: The bucket/container where docs are stored.
        folder_dir: Optional subdirectory within the bucket.
        connection_id: Airflow connection ID for reading docs.

    Returns:
        A PluginConfig with the correct docs directory URI.

    Example:
        >>> config = get_plugin_config(
        ...     cloud_provider="s3",
        ...     bucket_name="my-docs-bucket",
        ...     folder_dir="dbt-docs",
        ...     connection_id="aws_default",
        ... )
        >>> config.dbt_docs_dir
        's3://my-docs-bucket/dbt-docs'
    """
    scheme_map = {
        "s3": "s3",
        "gcs": "gs",
        "azure": "wasb",
    }

    scheme = scheme_map.get(cloud_provider)
    if scheme is None:
        raise ValueError(
            f"Unsupported cloud provider: '{cloud_provider}'. "
            f"Must be one of: {list(scheme_map.keys())}"
        )

    docs_dir = f"{scheme}://{bucket_name}"
    if folder_dir:
        docs_dir = f"{docs_dir}/{folder_dir}"

    logger.info("Plugin docs directory configured as: %s", docs_dir)

    return PluginConfig(
        dbt_docs_dir=docs_dir,
        dbt_docs_conn_id=connection_id,
    )
