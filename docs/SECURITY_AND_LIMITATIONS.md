# Security and Limitations

## Demo-only controls

- The local persona selector has no password and sends `X-User-ID`; it is suitable only for localhost demonstrations.
- SQLite is a single-host store, not a multi-user enterprise database.
- The server has no TLS. Keep the default `127.0.0.1` binding.
- Uploaded CSV evidence is stored unencrypted under `instance/uploads` using operating-system permissions.
- The UI is not a substitute for Microsoft Entra ID, Dataverse row ownership, business units, teams, auditing, retention, DLP, or Power BI RLS.

## Production controls required

1. Use Microsoft Entra authentication and least-privilege Dataverse roles.
2. Use user/team-owned business tables; test with non-admin accounts.
3. Use connection references and an approved production flow identity.
4. Enable auditing after storage review.
5. Mask or omit sensitive Current Value/Raw Line evidence.
6. Define retention: proposed 90 days for files/rows and two years for issues/actions.
7. Use environment variables only for non-secret settings; store secrets in an approved secret store.
8. Configure Power BI access and RLS separately from Dataverse.
9. Apply tenant DLP, license/capacity review, monitoring, managed solutions, and deployment approvals.
10. Complete privacy, deletion/cascade, and support-ownership approval before Production.

## Functional limitations inherited from the requirements

- One known Customer Master schema only.
- UTF-8 comma-delimited files with exact header order.
- No embedded commas, quoted fields, or multiline fields.
- Recommended 1,000 rows; do not exceed 5,000 without load tests and architecture review.
- Basic email and phone format checks only.
- No source-system auto-correction, fuzzy matching, ML anomaly detection, public portal, or cross-tenant access.
- Local HTML dashboard is a functional stand-in; the final analytics target is Power BI.

## Requirement clarifications used in the build

- The rule catalogue has nine rules whose weights total 100. Although FR-006 mentions required Country and OwnerEmail, the approved catalogue has no separate required-country or required-owner rule. Blank Country therefore fails DQ-R006; blank OwnerEmail fails DQ-R007. This avoids inventing extra weights.
- Blank Email creates DQ-R003 only; DQ-R004 is evaluated for nonblank Email values. Blank CustomerID creates DQ-R001 only and is excluded from duplicate applicability. Blank Phone is allowed and excluded from DQ-R009 applicability.
- An eight-column row fails the full file contract instead of becoming a row-level issue. This project documents that policy consistently.
