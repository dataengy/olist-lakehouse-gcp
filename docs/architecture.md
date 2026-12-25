**EN** | [RU](architecture.ru.md)

# Architecture: gcp

*Planned.* This page shows the target of the setup as far as its README states it. What the
README does not name is shown as open and is decided by [spec 001](../specs/001-gcp-deployment/spec.md).
The system context and the other setups: `docs/architecture/c4/README.md` in the parent project
[olist-lakehouse](https://github.com/dataengy/olist-lakehouse).

## Data path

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

## C4 level 2 — containers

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

## Deployment

Composer, Pub/Sub and BigQuery live in one Google Cloud project. ClickHouse Cloud is a managed service outside the project. Which store Looker reads, and whether a Looker instance is available at all, is open (parent question 12).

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

## Differences from the local core

| Capability | Local core | This setup |
|---|---|---|
| Broker | Kafka API: Redpanda or Kafka | Pub/Sub, not the Kafka API |
| Tables | Iceberg written by Spark | BigQuery |
| Serving | ClickHouse in a container | ClickHouse Cloud |
| Semantic layer and BI | MetricFlow, Cube, Metabase | Looker with LookML |
| Cost | the machine only | billed cloud resources; a ceiling is set first |

## Open points

- How this setup receives the stack-independent core when cloned alone (parent question 1).
- The roles of BigQuery and ClickHouse Cloud next to each other, and access to a Looker instance (parent question 12).
- Transformations: the README names no tool; dbt is expected to come with the shared core.
- How events get from Pub/Sub into BigQuery.
- The region.

**EN** | [RU](architecture.ru.md)
