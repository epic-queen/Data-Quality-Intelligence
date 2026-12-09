# Architecture

## Local runnable MVP

```text
Browser SPA (HTML/CSS/JavaScript)
        │ JSON over HTTP; X-User-ID demo identity
        ▼
Python ThreadingHTTPServer
        │ route authorization and orchestration
        ├── CSV contract + validation engine
        ├── scoring and duplicate registry
        ├── remediation and SLA service
        └── read/write transactions
        ▼
SQLite database + uploaded CSV evidence
```

Runtime dependencies are limited to Python’s standard library: `http.server`, `sqlite3`, `json`, `pathlib`, `uuid`, and date/time modules.

## Data flow

1. The browser reads the selected CSV as UTF-8 text and sends it with dataset metadata.
2. The server stores the file under `instance/uploads` and creates a Draft dataset.
3. Submit sets Submitted, then Processing, creates a run and correlation ID, validates the complete contract before creating rows, preloads country/owner references, and creates typed Data Row records.
4. The rule engine evaluates DQ-R001 through DQ-R009. Duplicate normalization is `trim + lowercase`; every member of a repeated group, including the first row, is flagged.
5. Automatic issue uniqueness is `dataset_id|data_row_id|rule_code` and is protected by a unique database constraint.
6. The score is `max(0, 100 - Σ(weight × failed/applicable))`. Phone, email-format, and duplicate rules use applicable nonblank rows; all other rules use total rows.
7. The dataset and run are completed, or a safe error and correlation ID are stored on failure.
8. Steward and manager actions create immutable Remediation Action rows.

## Tables

The SQLite schema mirrors the nine Dataverse tables:

- `datasets`
- `data_rows`
- `quality_rules`
- `issues`
- `remediation_actions`
- `data_owners`
- `reference_values`
- `duplicate_keys`
- `processing_runs`

`users` is an extra local-only table that provides the four demo personas.

## HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Public health check. |
| GET | `/api/bootstrap` | Return demo personas. |
| GET | `/api/state` | Dashboard, dataset, issue and rule summaries. |
| POST | `/api/datasets` | Save Draft or save+submit a dataset. |
| POST | `/api/datasets/{id}/submit` | Submit a Draft. |
| GET | `/api/datasets/{id}` | Dataset, rows, issues and runs. |
| POST | `/api/issues/manual` | Register a manual issue. |
| POST | `/api/issues/{id}/action` | Assign/start/resolve/verify/reject. |
| GET | `/api/issues/{id}` | Issue evidence and action timeline. |
| POST | `/api/admin/rules/{id}/toggle` | Enable/disable rule (Administrator). |
| POST | `/api/admin/run-sla` | Mark overdue open issues. |

Every protected request must include a valid local `X-User-ID`. This mechanism is for a single-computer demo only.

## Error handling

- The whole file contract is checked before business rows are written.
- Expected user/input failures return safe messages.
- Every run receives a GUID correlation ID.
- Technical stack details are kept in `processing_runs.technical_error` and are not returned by normal API detail routes.
- An input failure sets the Dataset and Processing Run to Failed without presenting partial rows as Completed.

## Power Platform target mapping

| Local component | Power Platform target |
|---|---|
| Browser SPA | Power Apps canvas app |
| SQLite | Microsoft Dataverse |
| Python processing service | Power Automate DQI-01 through DQI-05 |
| Dashboard tables/cards | Power BI semantic model and report |
| CLI/config CSV | Configuration seed import/deployment workbook |
| Local role check | Microsoft Entra ID + Dataverse security roles + optional Power BI RLS |
