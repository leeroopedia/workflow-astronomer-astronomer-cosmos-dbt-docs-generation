"""
Cloud storage upload functions for dbt documentation artifacts.

Provides standalone upload functions for S3, GCS, and Azure Blob Storage
that can be used as callbacks or called directly. These are useful when you
need more control over the upload process than what the built-in Cosmos
docs operators provide.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Standard dbt docs artifacts that must be uploaded
REQUIRED_ARTIFACTS = ["index.html", "manifest.json", "catalog.json"]


def upload_docs_to_cloud(
    project_dir: str | Path,
    cloud_provider: str,
    connection_id: str,
    bucket_name: str,
    folder_dir: str | None = None,
    artifacts: list[str] | None = None,
) -> list[str]:
    """Upload dbt documentation artifacts to cloud storage.

    This function uploads the generated dbt docs artifacts from the project's
    target/ directory to the specified cloud storage bucket.

    Args:
        project_dir: Path to the dbt project directory containing target/.
        cloud_provider: Cloud provider ("s3", "gcs", or "azure").
        connection_id: Airflow connection ID for authentication.
        bucket_name: Target bucket/container name.
        folder_dir: Optional subdirectory prefix within the bucket.
        artifacts: List of filenames to upload. Defaults to
            ["index.html", "manifest.json", "catalog.json"].

    Returns:
        List of uploaded file paths in cloud storage.

    Raises:
        FileNotFoundError: If any required artifact is missing from target/.
        ValueError: If cloud_provider is unsupported.
    """
    artifacts = artifacts or REQUIRED_ARTIFACTS
    target_dir = Path(project_dir) / "target"

    # Verify all artifacts exist
    missing = [f for f in artifacts if not (target_dir / f).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing documentation artifacts in {target_dir}: {missing}. "
            f"Run 'dbt docs generate' first."
        )

    upload_fn = _get_upload_function(cloud_provider)
    uploaded: list[str] = []

    for filename in artifacts:
        local_path = str(target_dir / filename)
        remote_key = f"{folder_dir}/{filename}" if folder_dir else filename
        upload_fn(
            local_path=local_path,
            bucket_name=bucket_name,
            remote_key=remote_key,
            connection_id=connection_id,
        )
        uploaded.append(remote_key)
        logger.info("Uploaded %s to %s://%s/%s", filename, cloud_provider, bucket_name, remote_key)

    return uploaded


def _get_upload_function(cloud_provider: str) -> Any:
    """Return the upload function for the given cloud provider."""
    providers = {
        "s3": _upload_to_s3,
        "gcs": _upload_to_gcs,
        "azure": _upload_to_azure,
    }
    fn = providers.get(cloud_provider)
    if fn is None:
        raise ValueError(
            f"Unsupported cloud provider: '{cloud_provider}'. "
            f"Must be one of: {list(providers.keys())}"
        )
    return fn


def _upload_to_s3(
    local_path: str,
    bucket_name: str,
    remote_key: str,
    connection_id: str,
) -> None:
    """Upload a file to AWS S3."""
    from airflow.providers.amazon.aws.hooks.s3 import S3Hook

    hook = S3Hook(
        connection_id,
        extra_args={"ContentType": "text/html"},
    )
    hook.load_file(
        filename=local_path,
        bucket_name=bucket_name,
        key=remote_key,
        replace=True,
    )


def _upload_to_gcs(
    local_path: str,
    bucket_name: str,
    remote_key: str,
    connection_id: str,
) -> None:
    """Upload a file to Google Cloud Storage."""
    from airflow.providers.google.cloud.hooks.gcs import GCSHook

    hook = GCSHook(connection_id)
    hook.upload(
        filename=local_path,
        bucket_name=bucket_name,
        object_name=remote_key,
    )


def _upload_to_azure(
    local_path: str,
    bucket_name: str,
    remote_key: str,
    connection_id: str,
) -> None:
    """Upload a file to Azure Blob Storage."""
    from airflow.providers.microsoft.azure.hooks.wasb import WasbHook

    hook = WasbHook(connection_id)
    hook.load_file(
        file_path=local_path,
        container_name=bucket_name,
        blob_name=remote_key,
        overwrite=True,
    )
