"""Parse check of the Composer DAG. Run by `just test-dag` in its own environment with Airflow and Cosmos,
the way Composer has them: without dbt. Needs dbt/target/manifest.json (`just dbt-prepare`).
"""

import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parent.parent / "dags" / "olist_lakehouse.py"
spec = importlib.util.spec_from_file_location(path.stem, path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

dag = module.DAG
tasks = set(dag.task_ids)
assert "load_raw" in tasks, tasks
fct_orders = sorted(t for t in tasks if t.startswith("dbt.fct_orders"))
assert fct_orders, tasks  # Cosmos rendered the core models from the manifest
# The core models that read raw tables wait for the load.
assert "load_raw" in dag.get_task(sorted(t for t in tasks if t.startswith("dbt.core_orders"))[0]).upstream_task_ids
print(f"ok: {len(tasks)} tasks, e.g. {fct_orders}")
