"""The BigQuery side of the adaptation: raw tables from the contract, the dbt project wired to the core package,
and a teardown that matches the deploy.

Offline: nothing here talks to GCP. The dbt check parses the project with made-up settings.
"""

import json
import os
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

from olist_gcp import load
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


def test_load_raw_replaces_every_table_of_the_contract(monkeypatch):
    jobs = {}

    class FakeClient:
        def __init__(self, project, location):
            self.project, self.location = project, location

        def create_dataset(self, dataset, exists_ok):
            self.dataset = (dataset, exists_ok)

        def load_table_from_file(self, f, destination, job_config):
            assert (self.location, self.dataset) == ("EU", ("raw_ds", True))  # the dataset is there before the load
            jobs[destination] = job_config
            rows = len(f.readlines()) - 1
            return SimpleNamespace(result=lambda: SimpleNamespace(output_rows=rows))

    monkeypatch.setattr(load.bigquery, "Client", FakeClient)
    monkeypatch.setenv("OLIST_DATA_DIR", str(ROOT / "core" / "tests" / "fixtures"))
    monkeypatch.setenv("OLIST_RAW_SCHEMA", "raw_ds")
    monkeypatch.setenv("BIGQUERY_PROJECT", "test-project")
    monkeypatch.setenv("BIGQUERY_LOCATION", "EU")

    rows = load.load_raw()

    assert rows.keys() == {t.name for t in TABLES}
    assert rows["orders"] == 3
    assert {d: (c.schema, c.skip_leading_rows, c.write_disposition) for d, c in jobs.items()} == {
        f"test-project.raw_ds.{t.name}": (table_schema(t, RAW_TYPES), 1, "WRITE_TRUNCATE") for t in TABLES
    }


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


def test_teardown_removes_what_deploy_puts_into_composer():
    justfile = (ROOT / "Justfile").read_text(encoding="utf-8")
    deploy, teardown = justfile.split("\ndeploy:")[1].split("\nteardown:")
    folder = re.search(r'dags import .* --source "\$stage/([^"]+)"', deploy)[1]
    assert re.search(r"data import .* --destination (\S+)", deploy)[1] == folder
    assert re.findall(r"storage (dags|data) delete (\S+)", teardown) == [("dags", folder), ("data", folder)]
    variables = re.findall(r"(\w+)=", re.search(r'--update-env-variables "(.+)"', deploy)[1])
    assert re.search(r'--remove-env-variables "(.+)"', teardown)[1].split(",") == variables
