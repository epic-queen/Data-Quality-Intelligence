# Test Plan

## Automated tests

Run:

```bash
python -m unittest discover -s tests -v
```

The 21 tests validate:

- exact header, seven-column enforcement, trailing blanks, and max rows;
- email, phone, and ISO date checks;
- case/space-normalized duplicate detection for original and later rows;
- all non-duplicate rule families;
- clean-file 100 score;
- bad-file issue counts and 73.33 score;
- failed-file safety with zero business rows;
- reprocessing prevention;
- manual issue creation and action history;
- required resolution comment;
- steward/manager authorization boundaries;
- public health and persona bootstrap endpoints;
- protected state API;
- HTTP dataset processing and admin role enforcement.

## Manual functional tests

Use the requirement IDs TC-01 through TC-20. The key files are:

- TC-01: `data/sample_valid.csv`
- TC-02 through TC-09: `data/sample_with_errors.csv` or `data/generated_errors.csv`
- TC-10: `data/sample_wrong_header.csv`
- TC-11: add an eighth comma-delimited value to one row; expected Dataset Failed.
- TC-12: add trailing blank lines; expected ignored.
- TC-13: start with `--max-rows 3` and upload four rows; expected friendly failure.
- TC-15 through TC-17: use Steward and Manager personas.

## Volume tests

Generate and test 10, 100, and 1,000 rows. Record:

- total elapsed time;
- processing-run status;
- rows created;
- issues created;
- database size;
- browser screen response time.

Do not infer Power Automate performance from the local Python engine. Repeat 10/100/1,000 measurements in the Development and Test Power Platform environments.

## Accessibility checks

- Keyboard-only navigation through persona, navigation, forms, tables, and action buttons.
- Visible focus, Skip to content link, labels for all inputs, readable error text, and status text in addition to color.
- Zoom to 200% and test narrow/mobile layout.
- Screen-reader spot check for upload, dataset result, issue evidence, and action flow.

## Security checks

- Contributor receives 403 for rule administration.
- Steward receives 403 for Verify/Close.
- Direct API calls are tested, not just hidden buttons.
- Technical stack text is not returned in Dataset detail.
- In Power Platform, repeat with real non-admin Entra accounts and separately test Power BI RLS.

## Deployment smoke test

1. Health endpoint returns `ok`.
2. Clean sample completes at score 100.
3. Generated bad sample creates every expected rule code.
4. Resolve and verify one issue with two personas.
5. Stop/restart and confirm data persists.
6. Reset and rerun the clean sample.
