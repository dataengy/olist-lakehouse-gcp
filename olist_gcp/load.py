"""Raw layer on BigQuery: every table of the core contract, its CSV loaded with the contract's schema.

Run as `python -m olist_gcp.load` from the repository root, or call `load_raw()` from the Composer DAG.
"""

import os
from pathlib import Path

import yaml
from google.cloud import bigquery

from olist_core import Table, csv_path, load_contract

ROOT = Path(__file__).resolve().parent.parent
RAW_TYPES = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))["raw_types"]
TABLES = load_contract(ROOT / "core" / "contracts" / "olist.odcs.yaml")


def table_schema(table: Table, types: dict) -> list[bigquery.SchemaField]:
    """Contract columns in this stack's types; an optional column is NULLABLE."""
    return [
        bigquery.SchemaField(c.name, types[c.type], mode="REQUIRED" if c.required else "NULLABLE")
        for c in table.columns
    ]


def load_raw() -> dict[str, int]:
    """Replace every raw table with the content of its CSV. Returns the rows loaded per table."""
    client = bigquery.Client(project=os.environ["BIGQUERY_PROJECT"], location=os.environ["BIGQUERY_LOCATION"])
    dataset = os.environ["OLIST_RAW_SCHEMA"]
    client.create_dataset(dataset, exists_ok=True)
    rows = {}
    for table in TABLES:
        config = bigquery.LoadJobConfig(
            schema=table_schema(table, RAW_TYPES),
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,  # the header; csv_path has checked it against the contract
            allow_quoted_newlines=True,  # review comments hold line breaks inside quotes
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # full reload: the step is idempotent
        )
        with csv_path(os.environ["OLIST_DATA_DIR"], table).open("rb") as f:
            job = client.load_table_from_file(f, f"{client.project}.{dataset}.{table.name}", job_config=config)
        rows[table.name] = job.result().output_rows
    return rows


if __name__ == "__main__":
    for name, count in load_raw().items():
        print(f"{name}: {count}")
