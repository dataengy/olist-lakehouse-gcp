[EN](README.md) | **RU**

# Olist Lakehouse: gcp

Самостоятельное развёртывание в GCP: Composer, Pub/Sub, BigQuery, ClickHouse Cloud и Looker/LookML для семантического моделирования и BI.

Это самостоятельный репозиторий сетапа: он должен запускаться, будучи склонированным отдельно,
со своей точкой входа `make run` и сгенерированным `scripts/run/index.html`. Он же подключён к
родительскому проекту [olist-lakehouse](https://github.com/dataengy/olist-lakehouse) как git-сабмодуль `setups/gcp`.

**Статус:** фундамент. В репозитории лежат черновик спецификации, страница архитектуры и
заготовка runbook развёртывания; развёртывать пока нечего. Первый код, загрузчик в BigQuery и DAG для
Composer, ещё не в `main` и ни разу не запускался в GCP. Всё, что помечено *план*, описывает цель.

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

Когда в сетапе появится код, он подключит общее ядро [olist-lakehouse-core](https://github.com/dataengy/olist-lakehouse-core)
своим сабмодулем `core/`, поэтому родитель ему не нужен. Почему: ADR-0009 в `docs/adr/` родителя.

[EN](README.md) | **RU**
