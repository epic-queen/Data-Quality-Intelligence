# Requirements Traceability

Legend: **Implemented** = runnable locally; **Build pack** = specified in the Power Platform assets but requires a tenant; **Production gate** = intentionally requires organizational approval/configuration.

## Business requirements

| ID | Coverage | Evidence |
|---|---|---|
| BR-01 | Implemented | Dataset upload/list/detail and manual issue registration. |
| BR-02 | Implemented | Nine deterministic rules with row/rule evidence. |
| BR-03 | Implemented | Assignee and severity-based due dates. |
| BR-04 | Implemented | Status lifecycle and remediation action history. |
| BR-05 | Implemented + Build pack | Local dashboard/score; Power BI model and DAX assets. |
| BR-06 | Build pack | Solution, variables, connection references, managed Dev/Test/Prod path. |
| BR-07 | Implemented | Rule catalogue can be enabled/disabled; cloud table supports wording/severity/weight changes. |

## Functional requirements

| IDs | Coverage | Notes |
|---|---|---|
| FR-001–FR-005 | Implemented | Draft, file, one-time submit, processing run, one Data Row per nonblank line. |
| FR-006–FR-012 | Implemented | Required, duplicate, email, phone, country, date, owner checks. Blank Country maps to DQ-R006 and blank Owner to DQ-R007 per the nine-rule catalogue. |
| FR-013–FR-014 | Implemented | Evidence-rich issues and weighted 0–100 score. |
| FR-015–FR-019 | Implemented | Manual issue, assignment, resolve evidence, manager verify/reject, action history. |
| FR-020 | Implemented locally in lists; Build pack for delegable Power Apps filters | Core list/detail navigation is complete; tenant app adds Dataverse delegable controls. |
| FR-021 | Implemented + Build pack | Local KPIs/rule totals; Power BI pages and measures provided. |
| FR-022 | Implemented | Safe Dataset/Run errors, stage, technical log, correlation ID. |
| FR-023 | Implemented | Completed/Failed records are not automatically reprocessed; create a new version. |
| FR-024 | Partial locally + Build pack | Local rule enable/disable; Dataverse admin screens add full rule/owner/reference maintenance. |

## Non-functional requirements

| ID | Coverage | Notes |
|---|---|---|
| NFR-01 | Local server authorization; Production gate | Demo identity is explicitly non-production; Dataverse role matrix supplied. |
| NFR-02 | Implemented guidance | Synthetic data; Raw Line omitted; masking/privacy review required in Production. |
| NFR-03 | Testable | Zero-dependency local app; cloud 1,000-row timing must be measured. |
| NFR-04 | Implemented | Unique issue key, duplicate registry, contract-first processing, safe failure. |
| NFR-05 | Build pack | `dqi` naming, environment variables, blueprints, comments, structured assets. |
| NFR-06 | Implemented baseline + test plan | Labels, keyboard-friendly native controls, status text, responsive layout; formal tenant test remains. |
| NFR-07 | Implemented | Run status/stage/counts/timestamps/correlation/errors. |
| NFR-08 | Production gate | Proposed retention documented; business approval required. |
| NFR-09 | Build pack | Managed versions, rollback assets, connection reassignment and runbook. |
| NFR-10 | Enforced/documented | Local max-row setting; Dataflow/Fabric/Azure scale-out recommendation. |

## Items that cannot be completed outside the tenant

- Confirm licenses, request/capacity limits, storage, DLP, and environment governance.
- Create/export an authentic Dataverse solution ZIP and canvas `.msapp`.
- Bind live connection references and production service identity.
- Assign Entra users, teams, business units, and security roles.
- Publish/refresh a Power BI semantic model and test tenant RLS.
- Execute Test/Production managed imports, Solution Checker, UAT, approvals, and go-live monitoring.

These are deployment activities, not missing local code. Their exact inputs and checkpoints are included in `docs/POWER_PLATFORM_DEPLOYMENT.md` and `power-platform/`.
