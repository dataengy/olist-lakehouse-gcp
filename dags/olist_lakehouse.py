"""Composer DAG: load the raw Olist tables into BigQuery, then build the core dbt package with Cosmos.

`make deploy` puts this repository's folders under <dags>/olist-lakehouse-gcp/ with the layout kept,
so every path is derived from this file. Settings are the Composer environment variables named in
.env.template. Nothing is scheduled: a run starts only when triggered.
"""

import sys
from pathlib import Path

import yaml
from airflow.sdk import dag, task
from cosmos import DbtTaskGroup, ExecutionConfig, ExecutionMode, LoadMode, ProfileConfig, ProjectConfig, RenderConfig

ROOT = Path(__file__).resolve().parent.parent
DBT = ROOT / "dbt"
COMPOSER = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))["composer"]


@dag(schedule=None, catchup=False, tags=["olist"])
def olist_lakehouse():
    @task
    def load_raw() -> dict:
        sys.path[:0] = [str(ROOT), str(ROOT / "core")]  # the project is deployed as plain folders, not installed
        from olist_gcp.load import load_raw as load

        return load()

    models = DbtTaskGroup(
        group_id="dbt",
        # The manifest and the core package come with the deploy: the Composer image has no dbt to parse or fetch with.
        # Every model lives in the core package, so that is where Cosmos is told to look for the models folder.
        project_config=ProjectConfig(
            dbt_project_path=DBT,
            manifest_path=DBT / "target" / "manifest.json",
            models_relative_paths=["dbt_packages/olist_core/models"],
            install_dbt_deps=False,
        ),
        profile_config=ProfileConfig(
            profile_name="olist", target_name="bigquery", profiles_yml_filepath=DBT / "profiles.yml"
        ),
        render_config=RenderConfig(load_method=LoadMode.DBT_MANIFEST),
        execution_config=ExecutionConfig(
            execution_mode=ExecutionMode.VIRTUALENV, virtualenv_dir=Path(COMPOSER["dbt_virtualenv_dir"])
        ),
        operator_args={"py_requirements": COMPOSER["dbt_requirements"], "py_system_site_packages": False},
    )
    load_raw() >> models


DAG = olist_lakehouse()
