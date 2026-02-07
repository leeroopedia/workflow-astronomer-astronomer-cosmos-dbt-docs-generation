#!/usr/bin/env python3
"""
Generate dbt documentation and upload to cloud storage.

This script provides a CLI entry point for the dbt docs generation workflow.
It loads configuration from a YAML file or environment variables, validates
the dbt project, and prints the configuration that would be used by the
Airflow DAG.

Usage:
    python scripts/generate_docs.py --config config/default.yaml
    python scripts/generate_docs.py --help
    python scripts/generate_docs.py --validate-only --project-dir /path/to/dbt
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import DocsGenerationSettings, load_settings
from src.plugin.hosting import get_plugin_config
from src.utils.validation import validate_dbt_project

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/default.yaml",
        help="Path to YAML configuration file (default: config/default.yaml)",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only validate the dbt project structure without generating docs",
    )
    parser.add_argument(
        "--project-dir",
        type=str,
        default=None,
        help="Override the dbt project directory from config",
    )
    parser.add_argument(
        "--show-plugin-config",
        action="store_true",
        help="Show the Airflow plugin configuration for hosting docs",
    )
    args = parser.parse_args()

    logger.info("Loading configuration from %s", args.config)
    settings = load_settings(args.config)

    if args.project_dir:
        settings.dbt_project_dir = args.project_dir

    # Show current configuration
    logger.info("Configuration:")
    logger.info("  dbt project dir:  %s", settings.dbt_project_dir)
    logger.info("  profile name:     %s", settings.profile_name)
    logger.info("  target name:      %s", settings.target_name)
    logger.info("  cloud provider:   %s", settings.cloud_provider)
    logger.info("  storage conn ID:  %s", settings.storage_conn_id)
    logger.info("  bucket name:      %s", settings.bucket_name)
    logger.info("  folder dir:       %s", settings.folder_dir or "(root)")
    logger.info("  install deps:     %s", settings.install_deps)
    logger.info("  DAG ID:           %s", settings.dag_id)
    logger.info("  schedule:         %s", settings.schedule)

    if args.validate_only:
        logger.info("Running validation only...")
        try:
            validate_dbt_project(settings.dbt_project_dir)
            logger.info("dbt project validation passed.")
        except FileNotFoundError as e:
            logger.error("Validation failed: %s", e)
            sys.exit(1)
        return

    if args.show_plugin_config:
        plugin_config = get_plugin_config(
            cloud_provider=settings.cloud_provider,
            bucket_name=settings.bucket_name,
            folder_dir=settings.folder_dir,
            connection_id=settings.storage_conn_id,
        )
        logger.info("Airflow Plugin Configuration ([cosmos] section):")
        for key, value in plugin_config.to_airflow_config().items():
            logger.info("  %s = %s", key, value)
        return

    logger.info(
        "To generate docs, deploy the DAG in dags/dbt_docs_dag.py to your "
        "Airflow environment. The DAG will run 'dbt docs generate' and upload "
        "artifacts to %s://%s/%s",
        settings.cloud_provider,
        settings.bucket_name,
        settings.folder_dir or "",
    )
    logger.info("DAG ID: %s, Schedule: %s", settings.dag_id, settings.schedule)


if __name__ == "__main__":
    main()
