# Power Platform Deployment Guide

This is the beginner build path for the cloud target. Complete it in a non-production Development environment. The local app is your behavior reference and test oracle.

## Before you start

Ask your administrator for:

- a Development environment with Dataverse;
- permission to create solutions, tables, apps, flows, choices, roles, environment variables, and connection references;
- the tenant’s licensing/capacity decision;
- one steward and one manager test account;
- a Power BI workspace and publishing rights.

Do not start Production deployment until retention, privacy, support identity, RLS, UAT, and volume are approved.

## Step 1 — Create publisher and solution

1. Open https://make.powerapps.com and select the Development environment.
2. Go to **Solutions → New solution → New publisher**.
3. Publisher display name: `DQI Publisher`; prefix: `dqi`.
4. Solution: `Data Quality Intelligence Platform`; version `1.0.0.0`.
5. Create everything below from inside this solution.
6. Create the environment variables listed in `power-platform/dataverse/environment-variables.csv`.
7. Create Dataverse and notification connection references; do not bind individual actions directly to personal connections.

Checkpoint: all new components appear in the intended solution.

## Step 2 — Create global choices

Use `power-platform/dataverse/choices.csv`. Create each choice once, publish it, and do not delete/recreate options after data exists. The seven required choices are Dataset Status, Issue Status, Severity, Issue Source, Rule Dimension, Rule Type, and Processing Run Status.

Checkpoint: choices can be selected while adding table columns.

## Step 3 — Create tables in dependency order

Use `tables.csv` and `columns.csv`.

1. Configuration: DQI Quality Rule, DQI Data Owner, DQI Reference Value.
2. Transaction parents: DQI Dataset.
3. Children: DQI Data Row, DQI Issue, DQI Remediation Action, DQI Processing Run.
4. Duplicate registry: DQI Duplicate Key.
5. Add lookups and relationships from `relationships.csv` after both sides exist.

Use user/team ownership for Dataset, Data Row, Issue, Remediation Action, and Processing Run. Use organization ownership for rules, owners, references, and duplicate keys.

Create alternate keys and wait for **Active** status:

- Quality Rule: Rule Code
- Data Owner: Owner Email
- Reference Value: List Name + Normalized Value, or one Composite Key text column
- Duplicate Key: Composite Key
- Issue: Unique Issue Key

Checkpoint: manually create a Dataset, Row, and linked Issue; navigate related records.

## Step 4 — Seed configuration

1. Import `quality-rules.csv` into DQI Quality Rule.
2. Import `reference-values.csv` into DQI Reference Value.
3. Copy `data-owners-template.csv`, replace example addresses with real test organizational accounts, and import it.
4. Confirm enabled rule weights total 100.
5. Confirm normalized countries are lowercase and owner records are Active.

Configuration rows are data, not automatically solution metadata. Store the approved seed files with each release.

## Step 5 — Build forms and views

Create Main forms with useful business fields; put GUID, correlation, and technical error fields on an Admin tab.

Views:

- Dataset: My Draft Datasets, Processing/Failed, Completed, All Active.
- Issue: My Open Issues, Critical Open, Overdue, Resolved Awaiting Verification, Closed.
- Admin: Active Rules, Active Owners, Active Country Values.

Publish and test lookup/choice labels.

## Step 6 — Create DQI Canvas App

1. In the solution choose **New → App → Canvas app**; responsive/tablet layout.
2. Add Dataverse tables: Dataset, Data Row, Issue, Rule, Action, Owner, Reference Value, Processing Run.
3. Build screens listed in `power-platform/power-apps/screen-map.csv`.
4. Use responsive containers and reusable header, navigation, status badge, KPI, empty-state, and confirmation components.
5. Use an Edit Form for Dataset creation; the Dataverse File control must remain inside the form.
6. Apply snippets from `power-platform/power-apps/power-fx.md`; choose generated logical names from IntelliSense instead of guessing them.
7. Add AccessibleLabel, logical TabIndex, inline error text, sufficient contrast, and text/icon status indicators.
8. Keep all input View-only after Status leaves Draft.
9. Save, publish, and share only after Dataverse roles exist.

Checkpoint: a contributor saves Draft, uploads a CSV, submits it, and sees the status banner/correlation ID.

## Step 7 — Build DQI-01 Process Dataset

Follow `power-platform/power-automate/DQI-01-process-dataset.md` exactly.

Critical settings:

- Dataverse modified-row trigger restricted to Status Submitted.
- Trigger concurrency on; degree 1.
- TRY/CATCH/FINALLY scopes.
- Exact header and MaxRows validation before row creation.
- Countries and owners listed once before the row loop; pagination enabled.
- Sequential row loop while incrementing variables.
- Alternate-key collision branch for duplicate registration is an expected path, not overall flow failure.
- Unique Issue Key set before create.
- Safe user error separated from technical flow output.

Test 10 rows before 100 and 1,000.

## Step 8 — Build remediation flows

- `DQI-02-record-issue-action.md`: trigger on Issue change, compare owner/status, create Action, set Resolved/Verified/Closed timestamps.
- `DQI-03-daily-sla-monitor.md`: daily recurrence in the approved business timezone, update open overdue issues, optionally group notifications by owner.
- DQI-04 Manual Recalculate Score is optional until rule-change governance is approved.
- DQI-05 failure notification is optional for the portfolio MVP; keep failure logging inside DQI-01 at minimum.

Checkpoint: steward resolves with required evidence; manager verifies/closes; Action rows identify actor/time.

## Step 9 — Build Power BI

1. In Power BI Desktop choose **Get data → Dataverse** and enter the Development environment URL.
2. Import Dataset, Data Row, Issue, Quality Rule, Remediation Action, and Processing Run.
3. Follow `power-platform/power-bi/model.md`.
4. Paste/adapt measures from `measures.dax`.
5. Build five pages: Executive Overview, Dataset Explorer, Rule Analysis, Remediation, Operations.
6. Reconcile every count to Dataverse views.
7. Publish to Development/Test workspace; configure credentials and refresh.
8. If domain restriction is needed, implement and test RLS with View as and real test accounts. Hidden pages are not security.

## Step 10 — Create roles and share

Use `power-platform/dataverse/security-roles.csv` as the privilege design checklist.

- DQI Contributor
- DQI Steward
- DQI Manager
- DQI Administrator
- DQI BI Service

Test each persona with non-admin accounts. Share the Canvas App and grant Power BI workspace/app access separately.

## Step 11 — Test

1. Execute TC-01 through TC-20 from `docs/TEST_PLAN.md` and the source requirements.
2. Run 10/100/1,000-row timing tests.
3. Run Solution Checker.
4. Test accessibility, privacy of flow history, alternate keys, expected duplicate branch, Power BI refresh/RLS, and a clean Test-environment import.

## Step 12 — Deploy through ALM

1. Development: unmanaged solution.
2. Increment version; export managed for Test.
3. In Test: import, bind connection references, set current environment-variable values, seed configuration, assign roles, enable flows, smoke-test, UAT.
4. Production: deploy the approved managed solution through pipeline/controlled import. No direct unmanaged edits.
5. Post-deploy: share app/report, enable flows, smoke-test, record owner/support route/version/release notes.
6. Retain the prior managed package and configuration export for rollback/forward-fix planning.

## Exit criteria

- Compliant clean file completes at score 100.
- Seeded negative cases produce exact expected rules and issue counts.
- Every automatic issue links Dataset → Row → Rule.
- Resolution, verification, due date, and Action history work with real role accounts.
- Power BI totals reconcile and RLS decision is documented/tested.
- Managed solution imports cleanly into Test with connections and values rebound.
