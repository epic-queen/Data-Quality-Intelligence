# Requirements Summary

## Goal

Create a governed Customer Master data-quality application where contributors upload a standardized CSV or register a manual issue; automation detects defects, assigns remediation, records evidence and errors; stewards resolve; managers verify and close; analytics reports quality, backlog, SLA and trends.

## MVP contract

- UTF-8 CSV.
- Exact header and order: `CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate`.
- No quoted commas, embedded line breaks, arbitrary schemas, Excel features, or source auto-correction.
- Recommended 1,000 rows; design ceiling 5,000 only after load testing.

## Nine approved rules

| Code | Check | Weight |
|---|---|---:|
| DQ-R001 | Customer ID required | 15 |
| DQ-R002 | Customer name required | 10 |
| DQ-R003 | Email required | 10 |
| DQ-R004 | Basic email format | 15 |
| DQ-R005 | Customer ID unique after trim/lowercase | 20 |
| DQ-R006 | Country in active reference list | 10 |
| DQ-R007 | Owner email mapped and active | 10 |
| DQ-R008 | ISO date and not future | 5 |
| DQ-R009 | Optional phone has 7–15 cleaned digits | 5 |

Weights total 100. Score is `max(0, 100 - Σ(weight × failed rows / applicable rows))`.

## Core data model

Nine business/configuration tables: Dataset, Data Row, Quality Rule, Issue, Remediation Action, Data Owner, Reference Value, Duplicate Key, Processing Run. Automatic issue uniqueness is Dataset + Row + Rule. Duplicate registry uniqueness is Dataset + normalized CustomerID.

## User experience

Screens cover Home, Datasets, Dataset Edit/Detail, Issues, Issue Detail, Manual Issue, Admin Rules, Admin Owners, and Error. Inputs are editable only in Draft. Resolve requires a comment. Close/verify is Manager/Admin only. Accessible labels, keyboard order, text status and delegable Dataverse filters are required.

## Automation

DQI-01 handles intake, parsing, validation, issues, duplicates, score, logs, and safe failures with TRY/CATCH/FINALLY. DQI-02 records assignment/status actions. DQI-03 marks overdue issues daily. DQI-04 score recalculation and DQI-05 failure notification are optional portfolio extensions.

## Analytics

Power BI Import model with Executive Overview, Dataset Explorer, Rule Analysis, Remediation, and Operations pages. Dataverse access and Power BI/RLS are separate security boundaries.

## Governance and ALM

Use custom publisher prefix `dqi`, a Development unmanaged solution, environment variables, connection references, least-privilege roles, approved service identity, auditing/privacy decisions, managed Test/Production deployment, configuration seeding, smoke/UAT, support ownership, release notes and rollback assets.

## Production gates

Confirm Development access, licensing/capacity, CSV/rule approval, real manager/steward accounts, retention/privacy, service identity, RLS decision, UAT sign-off, and maximum volume from load tests.
