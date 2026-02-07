#!/usr/bin/env python3
"""
Configure the Cosmos Airflow plugin for hosting dbt documentation.

This script generates the Airflow configuration entries needed to serve
dbt documentation through the Cosmos plugin in the Airflow UI. It outputs
the [cosmos] section that should be added to your airflow.cfg file.

Usage:
    python scripts/setup_plugin.py --provider s3 --bucket my-docs --conn-id aws_default
    python scripts/setup_plugin.py --config config/default.yaml
    python scripts/setup_plugin.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import load_settings
from src.plugin.hosting import get_plugin_config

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
        default=None,
        help="Path to YAML configuration file",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["s3", "gcs", "azure"],
        default=None,
        help="Cloud storage provider",
    )
    parser.add_argument(
        "--bucket",
        type=str,
        default=None,
        help="Cloud storage bucket/container name",
    )
    parser.add_argument(
        "--folder",
        type=str,
        default=None,
        help="Subdirectory within the bucket",
    )
    parser.add_argument(
        "--conn-id",
        type=str,
        default=None,
        help="Airflow connection ID for cloud storage",
    )
    args = parser.parse_args()

    if args.config:
        settings = load_settings(args.config)
        provider = settings.cloud_provider
        bucket = settings.bucket_name
        folder = settings.folder_dir
        conn_id = settings.storage_conn_id
    elif args.provider and args.bucket:
        provider = args.provider
        bucket = args.bucket
        folder = args.folder
        conn_id = args.conn_id
    else:
        parser.error("Either --config or both --provider and --bucket are required")
        return

    plugin_config = get_plugin_config(
        cloud_provider=provider,
        bucket_name=bucket,
        folder_dir=folder,
        connection_id=conn_id,
    )

    airflow_config = plugin_config.to_airflow_config()

    print("\n# Add the following to your airflow.cfg file:")
    print("[cosmos]")
    for key, value in airflow_config.items():
        print(f"{key} = {value}")
    print()

    logger.info(
        "After adding this configuration, the Cosmos plugin will serve "
        "dbt docs at /cosmos/dbt_docs in the Airflow UI."
    )


if __name__ == "__main__":
    main()
