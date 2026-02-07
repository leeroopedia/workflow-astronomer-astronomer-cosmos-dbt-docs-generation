"""
dbt Docs Generation DAG

This DAG generates dbt documentation artifacts (manifest.json, catalog.json,
index.html) and uploads them to cloud storage (S3, GCS, or Azure Blob Storage).
The uploaded docs can be served through the Cosmos Airflow UI plugin.

Configuration is loaded from config/default.yaml or environment variables.

Usage:
    Place this file in your Airflow DAGs directory. Ensure the config file
    exists or set the required DBT_DOCS_* environment variables.
"""

from __future__ import annotations

import os
from pathlib import Path

from airflow import DAG
from pendulum import datetime

from src.config.profile import create_profile_config
from src.config.settings import load_settings
from src.operators.docs import create_docs_operator

# Load settings from config file or environment variables
CONFIG_PATH = os.environ.get(
    "DBT_DOCS_CONFIG_PATH",
    str(Path(__file__).parent.parent / "config" / "default.yaml"),
)
settings = load_settings(CONFIG_PATH)

# Build the profile configuration
profile_config = create_profile_config(
    profile_name=settings.profile_name,
    target_name=settings.target_name,
    conn_id=settings.conn_id,
    profile_mapping_cls=settings.profile_mapping_cls,
    profile_args=settings.profile_args,
)

with DAG(
    dag_id=settings.dag_id,
    start_date=datetime(2024, 1, 1),
    schedule=settings.schedule,
    catchup=False,
    default_args={"retries": 1},
    doc_md=__doc__,
    tags=["dbt", "docs", "cosmos"],
) as dag:
    generate_and_upload_docs = create_docs_operator(
        task_id="generate_and_upload_dbt_docs",
        project_dir=settings.dbt_project_dir,
        profile_config=profile_config,
        cloud_provider=settings.cloud_provider,
        connection_id=settings.storage_conn_id,
        bucket_name=settings.bucket_name,
        folder_dir=settings.folder_dir,
        install_deps=settings.install_deps,
    )
