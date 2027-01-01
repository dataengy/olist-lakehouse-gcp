**EN** | [RU](README.ru.md)

# Olist Lakehouse: gcp

Standalone GCP deployment with Composer, Pub/Sub, BigQuery, ClickHouse Cloud, and Looker/LookML for semantic modeling and BI.

This is a standalone setup repository: it must run when cloned alone, with its own `make run`
entry point and a generated `scripts/run/index.html`. It is also attached to the parent project
[olist-lakehouse](https://github.com/dataengy/olist-lakehouse) as the git submodule `setups/gcp`.

**Status:** first code, *not verified* on GCP: `make run`, `make deploy` and `make teardown` were never run there.
Checked offline: the tests and the parse of the DAG. The code covers BigQuery, the dbt models of the core and the
Composer DAG; Pub/Sub, ClickHouse Cloud and Looker have none. The specification is a draft. Everything marked
*planned* describes the target.

## Quick start

Needs `make`, `just`, `uv`, `git`, `rsync` and `gcloud`, the Olist CSV files and a GCP project with billing enabled.

```bash
make init     # .env from .env.template, the submodule core/, the dependencies
              # then fill OLIST_DATA_DIR, BIGQUERY_PROJECT and BIGQUERY_LOCATION in .env
make doctor   # tools, keys of .env, headers of the CSV files, GCP credentials
make test     # offline tests
make run      # asks first; the project in .env pays for the storage and the queries
```

| Command | What it does |
|---|---|
| `make run` | Loads the CSV files into the dataset `OLIST_RAW_SCHEMA`, builds the dbt models of the core in `BIGQUERY_DATASET`, writes and opens `scripts/run/index.html`. Composer is not involved |
| `make test-dag` | Parses the DAG in a separate environment with Airflow and Cosmos, without access to GCP; the `BIGQUERY_*` keys must be filled |
| `make deploy` | Puts the setup into the **existing** Composer environment `COMPOSER_ENV_NAME`: the code into `dags/olist-lakehouse-gcp/`, the folder `OLIST_DATA_DIR` into `data/olist-lakehouse-gcp/`, and the variables `OLIST_DATA_DIR`, `OLIST_RAW_SCHEMA`, `BIGQUERY_PROJECT`, `BIGQUERY_LOCATION`, `BIGQUERY_DATASET`. It creates no environment and does not start the DAG `olist_lakehouse`: trigger it by hand |
| `make teardown` | Deletes both datasets with all their tables and, when `COMPOSER_ENV_NAME` is filled, the two folders and the five variables that `make deploy` puts there. If a step fails, the others still run and the command ends with an error |

`make run`, `make deploy` and `make teardown` ask for confirmation. `make teardown` leaves the Composer environment itself,
with its history of DAG runs and logs. The environment is billed while it exists: whoever created it deletes it.

## Stack

From the first paragraph above; "open" where it is silent and a specification has to decide.

| Capability | Technology |
|---|---|
| Orchestration | Composer |
| Messaging | Pub/Sub |
| Warehouse | BigQuery |
| Serving | ClickHouse Cloud |
| Semantic modelling and BI | Looker / LookML |
| Transformation | dbt package of the shared core (ADR-0009 in the parent) |

## Documents

| File | What it is |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Data path, C4 containers and deployment view |
| [docs/runbooks/deploy.md](docs/runbooks/deploy.md) | Deployment procedure: a stub, not verified |
| [specs/001-gcp-deployment/spec.md](specs/001-gcp-deployment/spec.md) | Draft specification of this setup |

## How work proceeds

Spec-Driven Development by the rules of the parent project: `specs/README.md`,
`specs/constitution.md` and `.ai/AGENTS.md` in [olist-lakehouse](https://github.com/dataengy/olist-lakehouse). The owner approves a
specification before any code or infrastructure is written. Documents are written in English
with a Russian twin `<name>.ru.md`.

## Relation to the parent

| Repository | Owner | Link type | Connected as | Local sibling clone |
|---|---|---|---|---|
| [olist-lakehouse](https://github.com/dataengy/olist-lakehouse) | dataengy | parent of this submodule | `setups/gcp` in the parent | `../olist-lakehouse` |
| [olist-lakehouse-core](https://github.com/dataengy/olist-lakehouse-core) | dataengy | submodule: contract, CSV check, dbt package | `core/` | `../olist-lakehouse-core` |

The shared core is this repository's own submodule, so the setup never needs the parent. Why: ADR-0009 in the parent's `docs/adr/`.

**EN** | [RU](README.ru.md)
