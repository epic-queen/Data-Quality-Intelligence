# DQI-01 Process Dataset

## Trigger

Microsoft Dataverse: **When a row is added, modified or deleted**.

- Change type: Modified
- Table: DQI Dataset
- Scope: Organization
- Filter/select columns so only the Status transition to Submitted starts processing
- Trigger concurrency: On; degree 1

## Variables

`CorrelationId` string = `guid()`; `CsvText` string; `Lines` array; `TotalRows` integer 0; `IssueCount` integer 0; `CurrentStage` string.

## Scopes

1. `TRY - Process`
2. `CATCH - Failure` — run after TRY failed/timed out/unexpectedly skipped
3. `FINALLY - Close Run` — run after both paths

## TRY sequence

1. Update Dataset to Processing; set start and Correlation ID.
2. Create Processing Run with Started.
3. Download the Dataverse File column.
4. Convert content to text if connector output is base64.
5. Normalize CRLF and split lines:

```text
split(replace(variables('CsvText'), decodeUriComponent('%0D'), ''), decodeUriComponent('%0A'))
```

6. Require exact header:

```text
CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate
```

7. Remove/ignore blank trailing lines. Reject data rows whose `split(line, ',')` length is not 7. Reject rows above `DQI Max Rows`.
8. List active Countries and Data Owners once. Enable pagination.
9. Apply to each `skip(variables('Lines'),1)` sequentially. Skip blank lines.
10. Create Data Row. Preserve Created Date as text.
11. Evaluate DQ-R001 to DQ-R009 in order. Blank Email gets Required only; email format applies when nonblank. Blank ID is excluded from duplicate registration. Blank Phone is allowed.
12. Create automatic issue key:

```text
concat(variables('DatasetId'),'|',outputs('DataRowId'),'|',variables('RuleCode'))
```

13. Duplicate key composite:

```text
concat(variables('DatasetId'),'|',toLower(trim(outputs('CustomerID'))))
```

Attempt Duplicate Key create. On expected alternate-key collision, retrieve existing registry, create DQ-R005 for current row, and once for First Data Row; set Duplicate Flag true. Configure this branch with Run after failure/timed out on the registry create only.
14. Update Data Row Issue Count and Is Valid.
15. After the loop, use paginated List rows scoped to Dataset to calculate totals and per-rule distinct failed rows.
16. Score: `max(0,100-sum(weight*failed/applicable))`; Phone denominator is nonblank phones, EmailFormat nonblank emails, Duplicate nonblank IDs.
17. Update Dataset Completed and Processing Run Succeeded.

## Due date

```text
if(equals(variables('Severity'),'Critical'), addDays(utcNow(),1),
if(equals(variables('Severity'),'High'), addDays(utcNow(),3),
if(equals(variables('Severity'),'Medium'), addDays(utcNow(),7), addDays(utcNow(),14))))
```

## CATCH

- Dataset: Failed, safe error, completion timestamp, correlation.
- Processing Run: Failed, failed stage, safe error, technical result/output, counts achieved.
- Never expose connection details or sensitive file content in the canvas app.

## FINALLY

Set Run end time and terminate with explicit Succeeded/Failed status. Test the known duplicate collision path so it does not trigger overall CATCH.
