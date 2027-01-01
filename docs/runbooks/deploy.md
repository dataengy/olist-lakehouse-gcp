**EN** | [RU](deploy.ru.md)

# Runbook: deploying gcp

*Not verified: nothing was ever deployed.* This page fixes the shape of the procedure and what
must be known before the first deployment. A command appears here only after it was run; the commands
that exist but were never run on GCP are in the [README](../../README.md#quick-start).
Target picture: [architecture](../architecture.md). Requirements: [spec 001](../../specs/001-gcp-deployment/spec.md).

## Before the first deployment

- [ ] The specification is approved and its plan is written.
- [ ] The cost drivers below are reviewed and a spending ceiling is set.
- [ ] The teardown command exists and was tried on an empty deployment.

## Prerequisites (expected)

- A Google Cloud project with billing enabled.
- The `gcloud` command-line tool.
- A ClickHouse Cloud organisation.
- Access to a Looker instance (open).
- An infrastructure-as-code tool; chosen in the plan.
- `make` and `just`.

## Configuration (planned)

`make init` creates `.env` from `.env.template`. Every key is required; there are no defaults.
Secrets stay outside the repository.

## Deploy (planned)

`make doctor` checks the prerequisites, `make run` deploys. The run generates and opens
`scripts/run/index.html` with the service URLs.

## Verify (planned)

Every URL on the run page answers; the served datasets pass the shared data contracts.

## Tear down (planned)

One command removes everything the deployment created: the BigQuery datasets, the DAG, the files and the
variables this setup puts into a Composer environment, and the environment itself if the setup created it. After it, none of the cost drivers below may show a running resource.

## Cost drivers

- The Composer environment: billed while it exists, not only while it works.
- BigQuery storage and queries.
- Pub/Sub message volume.
- The ClickHouse Cloud service.
- A Looker instance, if one is used.

## Troubleshooting

Empty until the first deployment.

**EN** | [RU](deploy.ru.md)
