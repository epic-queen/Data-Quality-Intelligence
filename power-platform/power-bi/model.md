# Power BI Model

Use Import mode for the MVP.

## Load

DQI Dataset, DQI Data Row, DQI Issue, DQI Quality Rule, DQI Remediation Action, DQI Processing Run.

## Model

- Dataset 1:* Data Row
- Dataset 1:* Issue
- Dataset 1:* Processing Run
- Quality Rule 1:* Issue
- Issue 1:* Remediation Action
- Create a Date table and mark it as the date table.
- Active Date relationship to Dataset Submitted On; use inactive relationships for issue dates where measures require them.
- Prefer single-direction filters and a star-style model. Hide GUID/technical columns.

## Pages

1. Executive Overview — weighted score, critical open, overdue, score trend, issues by dimension/domain.
2. Dataset Explorer — dataset table, score distribution, rows checked, drill-through.
3. Rule Analysis — failure rate by rule/severity/field and recurring rules.
4. Remediation — backlog, aging, due status, owner workload, resolution trend.
5. Operations — run success, duration, rows/run, failure stage, error count.

## Security

Dataverse permission does not automatically become Power BI model security. Configure workspace/app access and, if required, dynamic RLS mapping `USERPRINCIPALNAME()` to approved domain/owner. Test with View as and real users. Hidden pages are not security.
