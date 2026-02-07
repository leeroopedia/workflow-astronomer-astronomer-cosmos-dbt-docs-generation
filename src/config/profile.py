"""
Profile configuration for dbt docs generation.

Creates a ProfileConfig that connects to the target database. The dbt docs
generate command needs database access to compile the documentation catalog,
including column-level metadata, row counts, and table descriptions from the
database's information schema.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from cosmos import ProfileConfig
from cosmos.profiles import get_automatic_profile_mapping

logger = logging.getLogger(__name__)


def create_profile_config(
    profile_name: str,
    target_name: str,
    conn_id: str | None = None,
    profiles_yml_filepath: str | Path | None = None,
    profile_mapping_cls: str | None = None,
    profile_args: dict[str, Any] | None = None,
) -> ProfileConfig:
    """Create a ProfileConfig for dbt documentation generation.

    Supports two modes:
    1. Using a profiles.yml file directly (set profiles_yml_filepath).
    2. Using Cosmos profile mapping from an Airflow connection (set conn_id).

    Args:
        profile_name: The dbt profile name.
        target_name: The dbt target name (e.g., "dev", "prod").
        conn_id: Airflow connection ID for automatic profile mapping.
        profiles_yml_filepath: Path to an existing profiles.yml file.
        profile_mapping_cls: Fully qualified class name for a specific profile
            mapping (e.g., "cosmos.profiles.postgres.user_pass.PostgresUserPasswordProfileMapping").
            If not provided with conn_id, automatic detection is used.
        profile_args: Additional arguments passed to the profile mapping
            (e.g., {"schema": "public"}).

    Returns:
        A configured ProfileConfig instance.

    Raises:
        ValueError: If neither conn_id nor profiles_yml_filepath is provided.

    Example:
        >>> config = create_profile_config(
        ...     profile_name="default",
        ...     target_name="dev",
        ...     conn_id="postgres_default",
        ...     profile_args={"schema": "public"},
        ... )
    """
    if profiles_yml_filepath:
        logger.info("Creating ProfileConfig from profiles.yml at %s", profiles_yml_filepath)
        return ProfileConfig(
            profile_name=profile_name,
            target_name=target_name,
            profiles_yml_filepath=profiles_yml_filepath,
        )

    if not conn_id:
        raise ValueError(
            "Either conn_id or profiles_yml_filepath must be provided. "
            "conn_id is needed to map an Airflow connection to a dbt profile; "
            "profiles_yml_filepath points to an existing profiles.yml file."
        )

    profile_args = profile_args or {}

    if profile_mapping_cls:
        logger.info("Using explicit profile mapping class: %s", profile_mapping_cls)
        mapping = _import_profile_mapping(profile_mapping_cls)(
            conn_id=conn_id,
            profile_args=profile_args,
        )
    else:
        logger.info("Auto-detecting profile mapping for connection: %s", conn_id)
        mapping = get_automatic_profile_mapping(
            conn_id=conn_id,
            profile_args=profile_args,
        )

    return ProfileConfig(
        profile_name=profile_name,
        target_name=target_name,
        profile_mapping=mapping,
    )


def _import_profile_mapping(class_path: str) -> type:
    """Dynamically import a profile mapping class from its fully qualified name.

    Args:
        class_path: Fully qualified class name
            (e.g., "cosmos.profiles.postgres.user_pass.PostgresUserPasswordProfileMapping").

    Returns:
        The profile mapping class.
    """
    import importlib

    module_path, class_name = class_path.rsplit(".", 1)
    module = importlib.import_module(module_path)
    return getattr(module, class_name)
