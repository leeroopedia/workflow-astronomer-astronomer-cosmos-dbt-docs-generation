"""
dbt Docs Generation - Multi-Cloud DAG

This DAG demonstrates generating dbt documentation and uploading to multiple
cloud providers simultaneously (S3, GCS, and Azure). Each cloud upload runs
as a separate task for independent failure handling.

This is useful when you need to serve documentation from multiple locations
or want redundancy across cloud providers.
"""

from __future__ import annotations

import os
from pathlib import Path

from airflow import DAG
from pendulum import datetime

from src.config.profile import create_profile_config
from src.operators.docs import create_docs_operator

# Configuration - customize these values for your environment
DBT_PROJECT_DIR = os.environ.get("DBT_PROJECT_DIR", "/usr/local/airflow/dbt/jaffle_shop")

profile_config = create_profile_config(
    profile_name="default",
    target_name="dev",
    conn_id="postgres_default",
    profile_args={"schema": "public"},
)

with DAG(
    dag_id="dbt_docs_multi_cloud",
    start_date=datetime(2024, 1, 1),
    schedule="@weekly",
    catchup=False,
    default_args={"retries": 1},
    doc_md=__doc__,
    tags=["dbt", "docs", "cosmos", "multi-cloud"],
) as dag:

    # Upload to S3
    docs_s3 = create_docs_operator(
        task_id="generate_dbt_docs_s3",
        project_dir=DBT_PROJECT_DIR,
        profile_config=profile_config,
        cloud_provider="s3",
        connection_id="aws_s3_conn",
        bucket_name="dbt-docs-bucket",
        folder_dir="dbt-docs",
        install_deps=True,
    )

    # Upload to GCS
    docs_gcs = create_docs_operator(
        task_id="generate_dbt_docs_gcs",
        project_dir=DBT_PROJECT_DIR,
        profile_config=profile_config,
        cloud_provider="gcs",
        connection_id="google_cloud_default",
        bucket_name="dbt-docs-bucket",
        folder_dir="dbt-docs",
        install_deps=True,
    )

    # Upload to Azure Blob Storage
    docs_azure = create_docs_operator(
        task_id="generate_dbt_docs_azure",
        project_dir=DBT_PROJECT_DIR,
        profile_config=profile_config,
        cloud_provider="azure",
        connection_id="wasb_default",
        bucket_name="dbt-docs-container",
        folder_dir="dbt-docs",
        install_deps=True,
    )
