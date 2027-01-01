# Внутренние и технические операции olist-lakehouse-gcp.
# Пользовательские команды — в Makefile (`make help`); он вызывает рецепты отсюда.
# Настройки — только из .env (см. .env.template); нет ключа или файла — ошибка.

set shell := ["bash", "-euo", "pipefail", "-c"]
set dotenv-load
set dotenv-required
set positional-arguments

default:
    @just --list --unsorted

# Подмодуль core, зависимости, dbt-пакет ядра
init:
    git submodule update --init
    uv sync
    just dbt-deps

# Проверка окружения: что есть, чего не хватает
doctor:
    #!/usr/bin/env bash
    set -uo pipefail
    bad=0
    for c in bash git uv rsync; do command -v "$c" >/dev/null && echo "  [ok]   $c" || { echo "  [MISS] $c"; bad=1; }; done
    gcloud --version >/dev/null 2>&1 && echo "  [ok]   gcloud" || { echo "  [MISS] gcloud не запускается — нужен для Composer (make deploy, make teardown)"; bad=1; }
    [ -f core/dbt/dbt_project.yml ] && echo "  [ok]   подмодуль core" || { echo "  [MISS] подмодуль core — make init"; bad=1; }
    for k in OLIST_DATA_DIR OLIST_RAW_SCHEMA BIGQUERY_PROJECT BIGQUERY_LOCATION BIGQUERY_DATASET; do
        [ -n "$(printenv "$k")" ] && echo "  [ok]   $k" || { echo "  [MISS] $k — заполните в .env (шаблон: .env.template)"; bad=1; }
    done
    uv run python -c 'import os; from olist_core import csv_path, load_contract; [csv_path(os.environ["OLIST_DATA_DIR"], t) for t in load_contract("core/contracts/olist.odcs.yaml")]' \
        && echo "  [ok]   CSV в OLIST_DATA_DIR соответствуют контракту" || { echo "  [MISS] CSV в OLIST_DATA_DIR не соответствуют контракту (см. ошибку выше)"; bad=1; }
    uv run python -c 'import google.auth; google.auth.default()' 2>/dev/null \
        && echo "  [ok]   учётные данные GCP" || { echo "  [MISS] учётные данные GCP — gcloud auth application-default login"; bad=1; }
    exit $bad

# Остановиться, если ключ .env пуст
[private]
require +keys:
    #!/usr/bin/env bash
    set -euo pipefail
    for k in "$@"; do
        [ -n "$(printenv "$k")" ] || { echo "Заполните $k в .env (шаблон: .env.template)" >&2; exit 1; }
    done

# dbt: пакет ядра
dbt-deps:
    uv run dbt deps --project-dir dbt

# dbt: manifest — по нему Cosmos строит задачи DAG
dbt-prepare: (require "OLIST_RAW_SCHEMA" "BIGQUERY_PROJECT" "BIGQUERY_LOCATION" "BIGQUERY_DATASET") dbt-deps
    uv run dbt parse --project-dir dbt --profiles-dir dbt

# Тесты: без обращения к GCP
test: dbt-deps
    uv run pytest

# Разбор DAG в отдельном окружении с Airflow и Cosmos, без dbt — как в Composer
test-dag: dbt-prepare
    AIRFLOW_HOME="$(mktemp -d)" uv run --no-project --with "apache-airflow>=3,<4" --with astronomer-cosmos python tests/dag_check.py

# Страница со ссылками: scripts/run/index.html из шаблона и .env
index:
    uv run python -c 'import os, string, sys; print(string.Template(open(sys.argv[1], encoding="utf-8").read()).substitute(os.environ))' scripts/run/index.template.html > scripts/run/index.html

# Сырые таблицы в BigQuery, модели dbt, страница со ссылками
[confirm("Загрузить CSV в BigQuery и собрать модели dbt в проекте из .env? Запросы идут за счёт этого проекта. (y/N)")]
run: (require "OLIST_DATA_DIR" "OLIST_RAW_SCHEMA" "BIGQUERY_PROJECT" "BIGQUERY_LOCATION" "BIGQUERY_DATASET") dbt-deps index
    uv run python -m olist_gcp.load
    uv run dbt build --project-dir dbt --profiles-dir dbt
    uv run python -m webbrowser "file://$PWD/scripts/run/index.html"

# ponytail: deploy и teardown не запускались ни разу (нет доступа к GCP); первый запуск — на песочнице.

# DAG, проект и CSV — в бакет окружения Composer (папки olist-lakehouse-gcp в dags/ и data/); настройки — в его переменные окружения
[confirm("Выложить проект и CSV в окружение Composer из .env и обновить его переменные (окружение перезапустится)? (y/N)")]
deploy: (require "OLIST_DATA_DIR" "COMPOSER_ENV_NAME" "COMPOSER_ENV_LOCATION") dbt-prepare
    #!/usr/bin/env bash
    set -euo pipefail
    stage="$(mktemp -d)"
    trap 'rm -rf "$stage"' EXIT
    # Раскладка репозитория сохраняется: DAG находит остальное относительно себя. -L: пакет ядра в dbt_packages — ссылка.
    mkdir -p "$stage/olist-lakehouse-gcp/core"
    rsync -aL --exclude __pycache__ --exclude logs dags dbt config olist_gcp "$stage/olist-lakehouse-gcp/"
    rsync -a --exclude __pycache__ core/olist_core core/contracts "$stage/olist-lakehouse-gcp/core/"
    env=(--project "$BIGQUERY_PROJECT" --location "$COMPOSER_ENV_LOCATION")
    gcloud composer environments storage dags import "${env[@]}" --environment "$COMPOSER_ENV_NAME" --source "$stage/olist-lakehouse-gcp"
    gcloud composer environments storage data import "${env[@]}" --environment "$COMPOSER_ENV_NAME" --source "$OLIST_DATA_DIR" --destination olist-lakehouse-gcp
    data_mount="$(uv run python -c 'import sys, yaml; print(yaml.safe_load(open(sys.argv[1], encoding="utf-8"))["composer"]["data_mount"])' config/config.yaml)"
    gcloud composer environments update "$COMPOSER_ENV_NAME" "${env[@]}" \
        --update-env-variables "OLIST_DATA_DIR=$data_mount/olist-lakehouse-gcp/$(basename "$OLIST_DATA_DIR"),OLIST_RAW_SCHEMA=$OLIST_RAW_SCHEMA,BIGQUERY_PROJECT=$BIGQUERY_PROJECT,BIGQUERY_LOCATION=$BIGQUERY_LOCATION,BIGQUERY_DATASET=$BIGQUERY_DATASET"

# Удалить датасеты со всем содержимым; если задан COMPOSER_ENV_NAME — и то, что в это окружение положил deploy
[confirm("Удалить датасеты OLIST_RAW_SCHEMA и BIGQUERY_DATASET в проекте из .env со всеми таблицами, а если задан COMPOSER_ENV_NAME — и папки olist-lakehouse-gcp в dags/ и data/ этого окружения и переменные, заданные deploy (окружение перезапустится)? (y/N)")]
teardown: (require "OLIST_RAW_SCHEMA" "BIGQUERY_PROJECT" "BIGQUERY_LOCATION" "BIGQUERY_DATASET")
    #!/usr/bin/env bash
    set -uo pipefail
    [ -z "$COMPOSER_ENV_NAME" ] || just require COMPOSER_ENV_LOCATION || exit 1
    bad=0
    # Сначала DAG: его запуск создал бы датасеты заново. Ошибка шага не отменяет остальные.
    if [ -n "$COMPOSER_ENV_NAME" ]; then
        env=(--quiet --project "$BIGQUERY_PROJECT" --location "$COMPOSER_ENV_LOCATION")
        gcloud composer environments storage dags delete olist-lakehouse-gcp "${env[@]}" --environment "$COMPOSER_ENV_NAME" || bad=1
        gcloud composer environments storage data delete olist-lakehouse-gcp "${env[@]}" --environment "$COMPOSER_ENV_NAME" || bad=1
        gcloud composer environments update "$COMPOSER_ENV_NAME" "${env[@]}" \
            --remove-env-variables "OLIST_DATA_DIR,OLIST_RAW_SCHEMA,BIGQUERY_PROJECT,BIGQUERY_LOCATION,BIGQUERY_DATASET" || bad=1
    else
        echo "COMPOSER_ENV_NAME пуст — в Composer ничего не удаляется."
    fi
    uv run python -c 'import os; from google.cloud import bigquery; c = bigquery.Client(project=os.environ["BIGQUERY_PROJECT"], location=os.environ["BIGQUERY_LOCATION"]); [c.delete_dataset(os.environ[k], delete_contents=True, not_found_ok=True) for k in ("OLIST_RAW_SCHEMA", "BIGQUERY_DATASET")]' || bad=1
    [ "$bad" = 0 ] || echo "Удалено не всё — см. ошибки выше." >&2
    exit $bad
