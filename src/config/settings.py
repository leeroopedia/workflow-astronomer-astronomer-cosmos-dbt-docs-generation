"""
Settings and configuration for the dbt docs generation workflow.

Loads configuration from a YAML file or environment variables to configure
the docs generation pipeline including cloud storage targets and Airflow
plugin settings.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


@dataclass
class DocsGenerationSettings:
    """Configuration for the dbt docs generation and upload workflow.

    Attributes:
        dbt_project_dir: Path to the dbt project directory.
        profile_name: The dbt profile name.
        target_name: The dbt target name.
        conn_id: Airflow connection ID for the database.
        cloud_provider: Cloud storage provider ("s3", "gcs", or "azure").
        storage_conn_id: Airflow connection ID for cloud storage.
        bucket_name: Target cloud storage bucket/container name.
        folder_dir: Optional subdirectory within the bucket.
        install_deps: Whether to run dbt deps before generating docs.
        dag_id: Airflow DAG ID for the docs generation DAG.
        schedule: Cron schedule for the DAG.
        profile_mapping_cls: Optional explicit profile mapping class.
        profile_args: Additional profile mapping arguments.
        dbt_docs_conn_id: Connection ID for the Airflow plugin to read docs.
        dbt_docs_dir: Cloud storage path for the plugin to serve docs.
    """

    dbt_project_dir: str = "/usr/local/airflow/dbt/project"
    profile_name: str = "default"
    target_name: str = "dev"
    conn_id: str = "postgres_default"
    cloud_provider: str = "s3"
    storage_conn_id: str = "aws_default"
    bucket_name: str = "dbt-docs"
    folder_dir: str | None = None
    install_deps: bool = True
    dag_id: str = "dbt_docs_generation"
    schedule: str = "@daily"
    profile_mapping_cls: str | None = None
    profile_args: dict[str, Any] = field(default_factory=dict)
    dbt_docs_conn_id: str | None = None
    dbt_docs_dir: str | None = None

    def __post_init__(self) -> None:
        valid_providers = ("s3", "gcs", "azure")
        if self.cloud_provider not in valid_providers:
            raise ValueError(
                f"cloud_provider must be one of {valid_providers}, "
                f"got '{self.cloud_provider}'"
            )


def load_settings(config_path: str | Path | None = None) -> DocsGenerationSettings:
    """Load workflow settings from a YAML config file or environment variables.

    Resolution order:
    1. YAML config file (if provided)
    2. Environment variables (DBT_DOCS_* prefix)
    3. Default values

    Args:
        config_path: Path to a YAML configuration file.

    Returns:
        A populated DocsGenerationSettings instance.

    Example:
        >>> settings = load_settings("config/default.yaml")
        >>> print(settings.cloud_provider)
        s3
    """
    config: dict[str, Any] = {}

    if config_path and Path(config_path).exists():
        logger.info("Loading configuration from %s", config_path)
        with open(config_path) as f:
            config = yaml.safe_load(f) or {}

    # Environment variable overrides (DBT_DOCS_ prefix)
    env_mapping = {
        "DBT_DOCS_PROJECT_DIR": "dbt_project_dir",
        "DBT_DOCS_PROFILE_NAME": "profile_name",
        "DBT_DOCS_TARGET_NAME": "target_name",
        "DBT_DOCS_CONN_ID": "conn_id",
        "DBT_DOCS_CLOUD_PROVIDER": "cloud_provider",
        "DBT_DOCS_STORAGE_CONN_ID": "storage_conn_id",
        "DBT_DOCS_BUCKET_NAME": "bucket_name",
        "DBT_DOCS_FOLDER_DIR": "folder_dir",
        "DBT_DOCS_INSTALL_DEPS": "install_deps",
        "DBT_DOCS_DAG_ID": "dag_id",
        "DBT_DOCS_SCHEDULE": "schedule",
    }

    for env_var, field_name in env_mapping.items():
        value = os.environ.get(env_var)
        if value is not None:
            if field_name == "install_deps":
                config[field_name] = value.lower() in ("true", "1", "yes")
            else:
                config[field_name] = value

    return DocsGenerationSettings(**config)
