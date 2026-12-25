"""The BigQuery side of the adaptation: raw schema from the contract, and the dbt project wired to the core package.

Offline: nothing here talks to GCP. The dbt check parses the project with made-up settings.
"""

import json
import os
import subprocess
from pathlib import Path

from olist_gcp.load import RAW_TYPES, TABLES, table_schema

ROOT = Path(__file__).resolve().parent.parent


def test_raw_schema_follows_the_contract():
    tables = {t.name: t for t in TABLES}
    orders = {f.name: (f.field_type, f.mode) for f in table_schema(tables["orders"], RAW_TYPES)}
    assert orders["order_id"] == ("STRING", "REQUIRED")
    assert orders["order_approved_at"] == ("DATETIME", "NULLABLE")  # optional in the contract; Olist time has no zone
    items = {f.name: f.field_type for f in table_schema(tables["order_items"], RAW_TYPES)}
    assert (items["order_item_id"], items["price"]) == ("INT64", "NUMERIC")
    geolocation = {f.name: f.field_type for f in table_schema(tables["geolocation"], RAW_TYPES)}
    assert geolocation["geolocation_lat"] == "FLOAT64"


def test_dbt_reads_raw_tables_where_the_loader_puts_them(tmp_path):
    env = {
        **os.environ,
        "OLIST_RAW_SCHEMA": "raw_ds",
        "BIGQUERY_PROJECT": "test-project",
        "BIGQUERY_LOCATION": "EU",
        "BIGQUERY_DATASET": "models_ds",
    }
    subprocess.run(
        ["dbt", "parse", "--project-dir", str(ROOT / "dbt"), "--profiles-dir", str(ROOT / "dbt"),
         "--target-path", str(tmp_path), "--log-path", str(tmp_path / "logs")],
        env=env,
        check=True,
    )
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    source = manifest["sources"]["source.olist_core.olist_raw.orders"]
    assert (source["database"], source["schema"]) == ("test-project", "raw_ds")
    model = manifest["nodes"]["model.olist_core.fct_orders"]
    assert (model["database"], model["schema"]) == ("test-project", "models_ds")
    assert {t.name for t in TABLES} == {s["name"] for s in manifest["sources"].values()}
