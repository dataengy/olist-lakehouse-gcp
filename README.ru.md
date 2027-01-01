[EN](README.md) | **RU**

# Olist Lakehouse: gcp

Самостоятельное развёртывание в GCP: Composer, Pub/Sub, BigQuery, ClickHouse Cloud и Looker/LookML для семантического моделирования и BI.

Это самостоятельный репозиторий сетапа: он должен запускаться, будучи склонированным отдельно,
со своей точкой входа `make run` и сгенерированным `scripts/run/index.html`. Он же подключён к
родительскому проекту [olist-lakehouse](https://github.com/dataengy/olist-lakehouse) как git-сабмодуль `setups/gcp`.

**Статус:** первый код, в GCP *не проверен*: `make run`, `make deploy` и `make teardown` там ни разу не запускались.
Проверено без GCP: тесты и разбор DAG. Код охватывает BigQuery, dbt-модели ядра и DAG для Composer;
для Pub/Sub, ClickHouse Cloud и Looker кода нет. Спецификация — черновик. Всё, что помечено *план*, описывает цель.

## Быстрый старт

Нужны `make`, `just`, `uv`, `git`, `rsync` и `gcloud`, CSV-файлы Olist и проект GCP с включённым биллингом.

```bash
make init     # .env из .env.template, сабмодуль core/, зависимости
              # затем заполните OLIST_DATA_DIR, BIGQUERY_PROJECT и BIGQUERY_LOCATION в .env
make doctor   # утилиты, ключи .env, заголовки CSV, учётные данные GCP
make test     # тесты без GCP
make run      # сначала спросит; за хранение и запросы платит проект из .env
```

| Команда | Что делает |
|---|---|
| `make run` | Загружает CSV в датасет `OLIST_RAW_SCHEMA`, собирает dbt-модели ядра в `BIGQUERY_DATASET`, создаёт и открывает `scripts/run/index.html`. Composer не участвует |
| `make test-dag` | Разбирает DAG в отдельном окружении с Airflow и Cosmos, без доступа к GCP; ключи `BIGQUERY_*` должны быть заполнены |
| `make deploy` | Выкладывает сетап в **существующее** окружение Composer `COMPOSER_ENV_NAME`: код в `dags/olist-lakehouse-gcp/`, папку `OLIST_DATA_DIR` в `data/olist-lakehouse-gcp/` и переменные `OLIST_DATA_DIR`, `OLIST_RAW_SCHEMA`, `BIGQUERY_PROJECT`, `BIGQUERY_LOCATION`, `BIGQUERY_DATASET`. Окружение не создаёт и DAG `olist_lakehouse` не запускает: его запускают вручную |
| `make teardown` | Удаляет оба датасета со всеми таблицами, а если заполнен `COMPOSER_ENV_NAME` — и две папки и пять переменных, которые кладёт туда `make deploy`. Если шаг не удался, остальные всё равно выполняются, а команда завершается ошибкой |

`make run`, `make deploy` и `make teardown` спрашивают подтверждение. `make teardown` оставляет само окружение Composer
с историей запусков DAG и логами. Окружение оплачивается, пока существует: удаляет его тот, кто создал.

## Стек

По первому абзацу выше; «открыто» там, где он молчит и решать должна спецификация.

| Возможность | Технология |
|---|---|
| Оркестрация | Composer |
| Обмен сообщениями | Pub/Sub |
| Хранилище | BigQuery |
| Витрины | ClickHouse Cloud |
| Семантическое моделирование и BI | Looker / LookML |
| Трансформации | dbt-пакет общего ядра (ADR-0009 родителя) |

## Документы

| Файл | Что это |
|---|---|
| [docs/architecture.ru.md](docs/architecture.ru.md) | Путь данных, контейнеры C4 и схема развёртывания |
| [docs/runbooks/deploy.ru.md](docs/runbooks/deploy.ru.md) | Процедура развёртывания: заготовка, не проверено |
| [specs/001-gcp-deployment/spec.ru.md](specs/001-gcp-deployment/spec.ru.md) | Черновик спецификации этого сетапа |

## Как идёт работа

Spec-Driven Development по правилам родительского проекта: `specs/README.md`,
`specs/constitution.md` и `.ai/AGENTS.md` в [olist-lakehouse](https://github.com/dataengy/olist-lakehouse). Владелец утверждает
спецификацию до того, как пишется код или инфраструктура. Документы пишутся на английском
с русским двойником `<name>.ru.md`.

## Связь с родителем

| Репозиторий | Владелец | Тип связи | Как подключён | Локальный соседний клон |
|---|---|---|---|---|
| [olist-lakehouse](https://github.com/dataengy/olist-lakehouse) | dataengy | родитель этого сабмодуля | `setups/gcp` в родителе | `../olist-lakehouse` |
| [olist-lakehouse-core](https://github.com/dataengy/olist-lakehouse-core) | dataengy | сабмодуль: контракт, проверка CSV, dbt-пакет | `core/` | `../olist-lakehouse-core` |

Общее ядро — собственный сабмодуль этого репозитория, поэтому родитель сетапу не нужен. Почему: ADR-0009 в `docs/adr/` родителя.

[EN](README.md) | **RU**
