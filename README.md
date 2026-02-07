# dbt Docs Generation with Astronomer Cosmos

> Generate dbt documentation and automatically upload it to cloud storage (S3, GCS, Azure) for hosting through the Airflow UI.

## Overview

### What is this?

This workflow automates the generation and publishing of dbt project documentation using [Astronomer Cosmos](https://github.com/astronomer/astronomer-cosmos). It runs `dbt docs generate` to produce documentation artifacts, uploads them to your cloud storage provider, and makes them accessible through a built-in Airflow UI plugin — all as a scheduled Airflow DAG.

### Why use this?

Keeping dbt documentation up to date is a manual chore. Without automation, teams often have stale docs that don't reflect the current state of data models, tests, or lineage. This workflow solves that by:

- Running documentation generation on a schedule (e.g., daily after your dbt models finish)
- Uploading artifacts to durable cloud storage instead of local filesystems
- Serving docs directly in the Airflow UI where your data team already works

### When to use this?

Use this workflow when you:

- Have a dbt project managed by Astronomer Cosmos in Airflow
- Want your team to access up-to-date dbt documentation without manual steps
- Need documentation hosted in cloud storage (S3, GCS, or Azure Blob Storage)
- Want a "set and forget" documentation pipeline that runs alongside your data pipelines

**Example use cases:**

- Daily docs regeneration after nightly dbt runs to keep lineage graphs current
- Publishing documentation to S3 for a data catalog portal
- Multi-cloud documentation hosting for organizations using multiple cloud providers

---

## Quick Start

### Prerequisites

- Python 3.10+
- Apache Airflow 2.7+
- [Astronomer Cosmos](https://github.com/astronomer/astronomer-cosmos) 1.5+
- dbt Core 1.5+
- An Airflow connection configured for your database
- An Airflow connection configured for your cloud storage provider

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-astronomer-astronomer-cosmos-dbt-docs-generation.git
cd workflow-astronomer-astronomer-cosmos-dbt-docs-generation
pip install -r requirements.txt
```

### Basic Usage

1. **Edit the configuration** to match your environment:

```bash
# Copy and customize the config for your cloud provider
cp config/s3_example.yaml config/default.yaml
# Edit config/default.yaml with your project path, connections, and bucket
```

2. **Deploy the DAG** to your Airflow instance:

```bash
# Copy the DAG and source files to your Airflow environment
cp dags/dbt_docs_dag.py $AIRFLOW_HOME/dags/
cp -r src/ $AIRFLOW_HOME/dags/
cp -r config/ $AIRFLOW_HOME/dags/
```

3. **Validate your setup** (optional):

```bash
python scripts/generate_docs.py --config config/default.yaml --validate-only --project-dir /path/to/dbt
```

4. **Configure the Airflow plugin** to serve docs in the UI:

```bash
python scripts/setup_plugin.py --config config/default.yaml
# Add the printed [cosmos] section to your airflow.cfg
```

---

## Project Structure

```
workflow-astronomer-astronomer-cosmos-dbt-docs-generation/
├── README.md
├── requirements.txt
├── .gitignore
├── config/                          # Pipeline configuration
│   ├── default.yaml                 # Default settings
│   ├── s3_example.yaml              # AWS S3 example config
│   ├── gcs_example.yaml             # Google Cloud Storage example config
│   └── azure_example.yaml           # Azure Blob Storage example config
├── src/                             # Core source code
│   ├── __init__.py
│   ├── config/                      # Configuration loading and profile setup
│   │   ├── __init__.py
│   │   ├── profile.py               # ProfileConfig factory
│   │   └── settings.py              # YAML/env-based settings loader
│   ├── operators/                   # Airflow operator factories
│   │   ├── __init__.py
│   │   └── docs.py                  # Cloud-provider-aware docs operator factory
│   ├── uploaders/                   # Cloud storage upload logic
│   │   ├── __init__.py
│   │   └── cloud.py                 # Standalone upload functions (S3/GCS/Azure)
│   ├── plugin/                      # Airflow plugin configuration
│   │   ├── __init__.py
│   │   └── hosting.py               # Plugin config generator
│   └── utils/                       # Validation and helper utilities
│       ├── __init__.py
│       └── validation.py            # dbt project and artifact validators
├── dags/                            # Airflow DAG definitions
│   ├── dbt_docs_dag.py              # Main docs generation DAG
│   └── dbt_docs_multi_cloud_dag.py  # Multi-cloud upload example DAG
├── scripts/                         # CLI entry points
│   ├── generate_docs.py             # Config validation and info script
│   └── setup_plugin.py              # Airflow plugin configuration helper
└── tests/                           # Unit tests
    ├── __init__.py
    ├── test_settings.py
    ├── test_validation.py
    └── test_plugin.py
```

**Why this structure?** This workflow is a data pipeline that generates artifacts and uploads them to cloud storage. The structure separates configuration (`config/`), core logic (`src/` with sub-modules for each concern), deployable DAGs (`dags/`), and CLI tooling (`scripts/`). Each cloud provider's logic is isolated in dedicated modules, making it straightforward to add new providers or customize upload behavior.

---

## Configuration

Configuration is loaded from a YAML file (default: `config/default.yaml`) with environment variable overrides using the `DBT_DOCS_` prefix.

### Key Parameters

| Parameter | Description | Default | Env Variable |
|-----------|-------------|---------|--------------|
| `dbt_project_dir` | Path to the dbt project on the Airflow worker | `/usr/local/airflow/dbt/jaffle_shop` | `DBT_DOCS_PROJECT_DIR` |
| `profile_name` | dbt profile name | `default` | `DBT_DOCS_PROFILE_NAME` |
| `target_name` | dbt target name | `dev` | `DBT_DOCS_TARGET_NAME` |
| `conn_id` | Airflow connection ID for the database | `postgres_default` | `DBT_DOCS_CONN_ID` |
| `cloud_provider` | Cloud storage provider (`s3`, `gcs`, `azure`) | `s3` | `DBT_DOCS_CLOUD_PROVIDER` |
| `storage_conn_id` | Airflow connection ID for cloud storage | `aws_default` | `DBT_DOCS_STORAGE_CONN_ID` |
| `bucket_name` | Target bucket/container name | `dbt-docs` | `DBT_DOCS_BUCKET_NAME` |
| `folder_dir` | Subdirectory within the bucket | `null` | `DBT_DOCS_FOLDER_DIR` |
| `install_deps` | Run `dbt deps` before docs generation | `true` | `DBT_DOCS_INSTALL_DEPS` |
| `dag_id` | Airflow DAG identifier | `dbt_docs_generation` | `DBT_DOCS_DAG_ID` |
| `schedule` | Cron schedule for the DAG | `@daily` | `DBT_DOCS_SCHEDULE` |

---

## Detailed Usage

### Step-by-Step Guide

The workflow executes these steps in sequence:

1. **Configure Profile** — Creates a `ProfileConfig` using either an Airflow connection (auto-mapped to a dbt profile) or an existing `profiles.yml` file. The profile must have read access to the database information schema for catalog generation.

2. **Set Up Cloud Storage** — An Airflow connection provides credentials for the target cloud storage. The connection ID is referenced in the configuration.

3. **Instantiate Docs Operator** — The factory in `src/operators/docs.py` selects the correct Cosmos operator (`DbtDocsS3Operator`, `DbtDocsGCSOperator`, or `DbtDocsAzureStorageOperator`) based on your `cloud_provider` setting.

4. **Generate Documentation** — At runtime, the operator executes `dbt docs generate`, producing `manifest.json` (project graph metadata), `catalog.json` (database schema info), and `index.html` (the documentation site).

5. **Upload to Cloud Storage** — The operator uploads all three artifacts to the configured bucket. Existing files are overwritten with the latest versions.

6. **Serve via Plugin** — The Cosmos Airflow plugin reads docs from cloud storage and serves them in the Airflow UI at `/cosmos/dbt_docs`.

### Provider-Specific Setup

**AWS S3:**
```yaml
cloud_provider: s3
storage_conn_id: aws_s3_conn     # Airflow AWS connection with S3 write access
bucket_name: my-dbt-docs-bucket
```

**Google Cloud Storage:**
```yaml
cloud_provider: gcs
storage_conn_id: google_cloud_default  # Airflow GCP connection
bucket_name: my-dbt-docs-bucket
```

**Azure Blob Storage:**
```yaml
cloud_provider: azure
storage_conn_id: wasb_default          # Airflow Azure connection
bucket_name: my-dbt-docs-container
```

### Multi-Cloud Upload

See `dags/dbt_docs_multi_cloud_dag.py` for an example that uploads to S3, GCS, and Azure simultaneously as independent tasks.

### Airflow Plugin Configuration

After uploading docs, configure the Cosmos plugin to serve them:

```bash
python scripts/setup_plugin.py --provider s3 --bucket my-docs --folder dbt-docs --conn-id aws_default
```

Add the output to your `airflow.cfg`:

```ini
[cosmos]
dbt_docs_dir = s3://my-docs/dbt-docs
dbt_docs_conn_id = aws_default
dbt_docs_index_file_name = index.html
```

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

This project uses type hints throughout. Run type checking with:

```bash
mypy src/
```

---

## References

- [Astronomer Cosmos](https://github.com/astronomer/astronomer-cosmos) — The open-source framework this workflow is built on
- [Cosmos: Generating Docs](https://astronomer.github.io/astronomer-cosmos/configuration/generating-docs.html) — Official documentation on dbt docs generation
- [Cosmos: Hosting Docs](https://astronomer.github.io/astronomer-cosmos/configuration/hosting-docs.html) — Official documentation on the Airflow UI plugin
- [dbt Docs](https://docs.getdbt.com/reference/commands/cmd-docs) — dbt's built-in documentation generation command

---

## License

This project is provided under the MIT License.
