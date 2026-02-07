"""Airflow plugin configuration for serving dbt documentation."""

from src.plugin.hosting import get_plugin_config

__all__ = ["get_plugin_config"]
