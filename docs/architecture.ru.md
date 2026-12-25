[EN](architecture.md) | **RU**

# Архитектура: gcp

*План.* Страница показывает цель сетапа настолько, насколько она описана в его README. То,
чего README не называет, показано как открытое и решается [спецификацией 001](../specs/001-gcp-deployment/spec.ru.md).
Контекст системы и остальные сетапы: `docs/architecture/c4/README.md` в родительском проекте
[olist-lakehouse](https://github.com/dataengy/olist-lakehouse). Подписи внутри схем оставлены английскими: это имена компонентов и команд.

## Путь данных

```mermaid
flowchart LR
    src[/"Olist dataset"/] --> ps[["Pub/Sub"]]
    src --> bq[("BigQuery")]
    ps --> bq
    bq --> ch[("ClickHouse Cloud")]
    bq --> lk["Looker<br/>LookML"]
    ch --> lk
    cmp["Composer"] -.-> bq
    cmp -.-> ch
```

## C4, уровень 2 — контейнеры

```mermaid
C4Container
    title gcp — containers (planned)
    Person(eng, "Engineer")
    Person(analyst, "Analyst")
    System_Ext(src, "Olist dataset")
    System_Boundary(s, "gcp setup") {
        Container(cmp, "Orchestrator", "Composer", "Schedules loads and builds")
        ContainerQueue(ps, "Messaging", "Pub/Sub", "Order events")
        ContainerDb(bq, "Warehouse", "BigQuery", "Raw, core and mart tables")
        ContainerDb(ch, "Serving store", "ClickHouse Cloud", "Marts; role next to BigQuery open")
        Container(lk, "Semantic model and BI", "Looker, LookML", "Metrics and dashboards")
    }
    Rel(eng, cmp, "Operates")
    Rel(cmp, bq, "Runs load and transformation jobs")
    Rel(bq, src, "Loads source files")
    Rel(ps, bq, "Delivers events")
    Rel(cmp, ch, "Loads marts")
    Rel(lk, bq, "Queries")
    Rel(lk, ch, "Queries")
    Rel(analyst, lk, "Views dashboards")
```

## Развёртывание

Composer, Pub/Sub и BigQuery находятся в одном проекте Google Cloud. ClickHouse Cloud — управляемый сервис вне проекта. Из какого хранилища читает Looker и доступен ли вообще экземпляр Looker — открытый вопрос (вопрос 12 родителя).

```mermaid
C4Deployment
    title gcp — deployment (planned)
    Deployment_Node(gcp, "Google Cloud", "project of the owner") {
        Deployment_Node(cmpn, "Cloud Composer", "managed Airflow environment") {
            Container(dags, "DAGs", "Airflow", "Schedule loads and builds")
        }
        Deployment_Node(psn, "Pub/Sub", "managed messaging") {
            Container(top, "Topics and subscriptions", "Pub/Sub", "Order events")
        }
        Deployment_Node(bqn, "BigQuery", "managed warehouse") {
            ContainerDb(ds, "Datasets", "BigQuery", "Raw, core and mart tables")
        }
    }
    Deployment_Node(chc, "ClickHouse Cloud", "managed service outside the project") {
        ContainerDb(ch, "Service", "ClickHouse", "Serving store")
    }
    Deployment_Node(lkn, "Looker", "instance; access open") {
        Container(lk, "LookML project", "LookML", "Semantic model and dashboards")
    }
    Rel(dags, ds, "Runs load and transformation jobs")
    Rel(top, ds, "Delivers events")
    Rel(dags, ch, "Loads marts")
    Rel(lk, ds, "Queries")
```

## Отличия от локального ядра

| Возможность | Локальное ядро | Этот сетап |
|---|---|---|
| Брокер | Kafka API: Redpanda или Kafka | Pub/Sub, не Kafka API |
| Таблицы | Iceberg, который пишет Spark | BigQuery |
| Витрины | ClickHouse в контейнере | ClickHouse Cloud |
| Семантический слой и BI | MetricFlow, Cube, Metabase | Looker с LookML |
| Расходы | только сама машина | платные облачные ресурсы; сначала задаётся потолок |

## Открытые пункты

- Как этот сетап получает независимое от стека ядро, будучи склонированным отдельно (вопрос 1 родителя).
- Роли BigQuery и ClickHouse Cloud рядом друг с другом и доступ к экземпляру Looker (вопрос 12 родителя).
- Трансформации: README не называет инструмент; dbt, как ожидается, придёт вместе с общим ядром.
- Как события попадают из Pub/Sub в BigQuery.
- Регион.

[EN](architecture.md) | **RU**
