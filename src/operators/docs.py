"""
Dbt docs generation operator factory.

Provides a unified factory function to create the appropriate Cosmos docs
operator (S3, GCS, or Azure) based on the cloud provider configuration.
Each operator runs `dbt docs generate` and uploads the resulting artifacts
(manifest.json, catalog.json, index.html) to the target cloud storage bucket.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from airflow.models import BaseOperator
from cosmos import ProfileConfig
from cosmos.operators import (
    DbtDocsAzureStorageOperator,
    DbtDocsGCSOperator,
    DbtDocsS3Operator,
)

logger = logging.getLogger(__name__)

# Map of cloud provider names to their Cosmos operator classes
PROVIDER_OPERATOR_MAP: dict[str, type[BaseOperator]] = {
    "s3": DbtDocsS3Operator,
    "gcs": DbtDocsGCSOperator,
    "azure": DbtDocsAzureStorageOperator,
}


def create_docs_operator(
    task_id: str,
    project_dir: str | Path,
    profile_config: ProfileConfig,
    cloud_provider: str,
    connection_id: str,
    bucket_name: str,
    folder_dir: str | None = None,
    install_deps: bool = True,
    **kwargs: Any,
) -> BaseOperator:
    """Create the appropriate dbt docs generation operator for a cloud provider.

    This factory function selects the correct Cosmos operator class based on
    the target cloud storage provider and returns a configured instance that
    will generate dbt docs and upload them on execution.

    Args:
        task_id: Airflow task ID for this operator.
        project_dir: Path to the dbt project directory.
        profile_config: ProfileConfig with database connection details.
        cloud_provider: Target cloud provider ("s3", "gcs", or "azure").
        connection_id: Airflow connection ID for the cloud storage provider.
        bucket_name: Target bucket/container name in cloud storage.
        folder_dir: Optional subdirectory within the bucket for uploads.
        install_deps: Whether to run `dbt deps` before generating docs.
        **kwargs: Additional keyword arguments passed to the operator.

    Returns:
        A configured docs generation operator instance.

    Raises:
        ValueError: If cloud_provider is not one of "s3", "gcs", or "azure".

    Example:
        >>> operator = create_docs_operator(
        ...     task_id="generate_docs",
        ...     project_dir="/path/to/dbt/project",
        ...     profile_config=profile_config,
        ...     cloud_provider="s3",
        ...     connection_id="aws_default",
        ...     bucket_name="my-docs-bucket",
        ... )
    """
    operator_cls = PROVIDER_OPERATOR_MAP.get(cloud_provider)
    if operator_cls is None:
        raise ValueError(
            f"Unsupported cloud provider: '{cloud_provider}'. "
            f"Must be one of: {list(PROVIDER_OPERATOR_MAP.keys())}"
        )

    logger.info(
        "Creating %s for task '%s' targeting %s://%s/%s",
        operator_cls.__name__,
        task_id,
        cloud_provider,
        bucket_name,
        folder_dir or "",
    )

    operator_kwargs: dict[str, Any] = {
        "task_id": task_id,
        "project_dir": str(project_dir),
        "profile_config": profile_config,
        "connection_id": connection_id,
        "bucket_name": bucket_name,
        "install_deps": install_deps,
        **kwargs,
    }

    if folder_dir:
        operator_kwargs["folder_dir"] = folder_dir

    return operator_cls(**operator_kwargs)
