from datetime import date, timedelta
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "data"
today = date.today()
valid_date = (today - timedelta(days=7)).isoformat()
future_date = (today + timedelta(days=7)).isoformat()
header = "CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate"
valid = "\n".join([
    header,
    f"C101,Asha Rao,asha@example.com,9876543210,India,steward1@example.com,{valid_date}",
    f"C102,Liam Smith,liam@example.com,2025550198,United States,manager@example.com,{valid_date}",
]) + "\n"
errors = "\n".join([
    header,
    f"C201,Asha Rao,asha@example.com,9876543210,India,steward1@example.com,{valid_date}",
    f"C202,,bad-email,12X,Atlantis,unknown@example.com,{future_date}",
    f" c201 ,Duplicate,dup@example.com,9876543210,India,steward1@example.com,{valid_date}",
    f"C204,No Owner,noowner@example.com,,India,,{valid_date}",
]) + "\n"
(root / "generated_valid.csv").write_text(valid, encoding="utf-8")
(root / "generated_errors.csv").write_text(errors, encoding="utf-8")
print("Created data/generated_valid.csv and data/generated_errors.csv")
