# Data-Quality-Intelligence


The Data Quality Intelligence Platform ✅ is a zero-third-party-dependency local web application for governing Customer Master CSV data. A Contributor uploads a strict seven-column CSV; Python validates the contract, evaluates configurable quality rules, calculates a weighted score, creates auditable issues, and assigns them to a Steward. The Steward sees the complete problematic record, enters a rule-valid correction, and applies it to a mutable working-clean dataset. The platform revalidates the full dataset after each accepted change. A Manager independently verifies issue remediation and reviews the clean output, an Administrator performs final approval and rule/SLA administration, and the approved versioned CSV can be downloaded. 



Steps of execution:


1.Extract the new ZIP into a fresh folder.
2.Open the extracted dqi-platform folder.
3.open cmd in that path
Run:
python app.py

If that does not work, use:

py app.py

Open this address in your browser:
http://127.0.0.1:5000
