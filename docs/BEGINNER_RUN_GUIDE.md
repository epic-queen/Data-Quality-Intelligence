# Beginner Run Guide

## 1. What you are about to run

This project checks Customer Master CSV files, creates row-level data-quality issues, calculates a weighted score, and lets a steward resolve issues before a manager closes them. It runs only on your computer and stores data in `instance/dqi.db`.

## 2. Install Python

1. Go to https://www.python.org/downloads/ and install Python 3.10 or newer.
2. On Windows, select **Add Python to PATH** during installation.
3. Open Terminal, PowerShell, or Command Prompt and check:

   ```bash
   python --version
   ```

   If that fails:
   - Windows: try `py --version`.
   - macOS/Linux: try `python3 --version`.

You do **not** need to install packages. `requirements.txt` is intentionally empty of third-party dependencies.

## 3. Unzip and open the project

1. Extract the downloaded ZIP.
2. Open the extracted `dqi-platform` folder.
3. Open a terminal in that folder:
   - Windows File Explorer: click the address bar, type `powershell`, press Enter.
   - macOS Finder: right-click the folder and use your Terminal shortcut, or run `cd` followed by the folder path.
   - VS Code: **File → Open Folder**, then **Terminal → New Terminal**.

## 4. Start the app

Run one command:

```bash
python app.py
```

Use `py app.py` or `python3 app.py` if that is the command that worked in Step 2.

You should see:

```text
DQI Platform is running at http://127.0.0.1:5000
Press Ctrl+C to stop.
```

Open http://127.0.0.1:5000 in a browser. Keep the terminal open while using the app.

## 5. First clean-file walkthrough

1. Select **Casey Contributor — Contributor**.
2. Select **New dataset**.
3. Enter a name such as `Valid Customer Master Demo`.
4. Leave the suggested owner and steward emails.
5. Choose `data/sample_valid.csv`.
6. Select **Save and submit**.
7. Expected result: **Completed**, 3 total rows, 3 valid rows, 0 issues, score 100.

This proves upload, contract validation, row ingestion, nine-rule evaluation, scoring, logging, and the dataset-detail screen.

## 6. Bad-file and remediation walkthrough

1. Go to **Datasets → New dataset**.
2. Upload `data/sample_with_errors.csv` and submit it.
3. As of 25 November 2026, expected result: 4 rows, 9 issues, score 73.33. If you run this after 1 December 2026, the fixed sample date is no longer in the future; run `python scripts/generate_demo_files.py` to create a fresh future-date sample.
4. Open an issue to inspect the CSV line, rule, field, value, severity, due date, and status.
5. Sign out and choose **Sam Steward**.
6. Open the issue, enter `Corrected in the source system`, and select **Resolve**.
7. Sign out and choose **Morgan Manager**.
8. Open the Resolved issue and select **Verify & close**.
9. Confirm the action timeline shows the resolver and verifier.

## 7. Test access roles

- **Casey Contributor:** upload datasets, create manual issues, read results; cannot administer rules or close issues.
- **Sam Steward:** assign, start, and resolve issues; cannot verify/close.
- **Morgan Manager:** can perform steward actions and verify/close.
- **Alex Administrator:** can also enable/disable rules and run the SLA monitor.

The browser hides unavailable buttons, and the server independently rejects unauthorized API actions.

## 8. Stop, restart, and reset

- Stop: focus the terminal and press **Ctrl+C**.
- Restart: run `python app.py` again. Existing data remains.
- Reset all local demo data:

  ```bash
  python -m dqi.cli init-db --reset
  ```

The reset deletes and recreates `instance/dqi.db`. Uploaded files in `instance/uploads` can be removed manually if you no longer need them.

## 9. Run automated tests

```bash
python -m unittest discover -s tests -v
```

Expected ending:

```text
Ran 21 tests
OK
```

The tests cover CSV contract checks, all rule families, duplicates, weighted score, failure logging, reprocessing prevention, issue resolution, role enforcement, live HTTP API calls, and health checks.

## 10. Optional command-line processing

```bash
python -m dqi.cli process-file data/sample_valid.csv --name "CLI valid demo"
```

Expected output includes `Completed`, `score=100.0`, and `issues=0`.

## 11. Optional settings

```bash
python app.py --host 127.0.0.1 --port 5050 --max-rows 1000
```

- Use a different port if 5000 is busy.
- Keep `--host 127.0.0.1` for a private local demo.
- Do not use `0.0.0.0` on an untrusted network.
- The design target is 1,000 rows. Do not raise above 5,000 without load testing.

## 12. Common problems

### `python` is not recognized
Use `py` on Windows or `python3` on macOS/Linux. Reinstall Python with PATH enabled if needed.

### Browser says the site cannot be reached
Check that the terminal still shows the running message. Try http://127.0.0.1:5000, not HTTPS. If port 5000 is busy, run `python app.py --port 5050`.

### CSV fails its header check
The first line must be exactly:

```text
CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate
```

Do not reorder columns. Save as UTF-8 CSV. This MVP rejects quoted commas and multiline fields by design.

### Dataset is Failed
Open its Processing Runs section. Read the safe message and correlation ID. Fix the input and create a new dataset version; Completed/Failed datasets are intentionally not resubmitted.

### Date test result changed
The static bad sample uses `2026-12-01`. Generate a date-relative sample:

```bash
python scripts/generate_demo_files.py
```

Then upload `data/generated_errors.csv`.

## 13. Moving to Microsoft Power Platform

The local app proves behavior; it is not the final cloud deployment. Follow `docs/POWER_PLATFORM_DEPLOYMENT.md` in order. You need a Development environment with Dataverse, maker permissions, Power Platform licensing, connection references, test users, and a Power BI workspace. The structured source values are in `power-platform/`.
