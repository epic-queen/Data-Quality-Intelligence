DROP TABLE IF EXISTS remediation_actions;
DROP TABLE IF EXISTS issues;
DROP TABLE IF EXISTS duplicate_keys;
DROP TABLE IF EXISTS data_rows;
DROP TABLE IF EXISTS processing_runs;
DROP TABLE IF EXISTS datasets;
DROP TABLE IF EXISTS quality_rules;
DROP TABLE IF EXISTS data_owners;
DROP TABLE IF EXISTS reference_values;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  display_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  role TEXT NOT NULL CHECK(role IN ('Contributor','Steward','Manager','Administrator'))
);

CREATE TABLE datasets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  dataset_number TEXT UNIQUE,
  dataset_name TEXT NOT NULL,
  dataset_type TEXT NOT NULL DEFAULT 'Customer Master',
  data_domain TEXT NOT NULL DEFAULT 'Customer',
  source_system TEXT,
  business_owner TEXT NOT NULL,
  data_steward TEXT,
  file_name TEXT,
  file_path TEXT,
  status TEXT NOT NULL DEFAULT 'Draft' CHECK(status IN ('Draft','Submitted','Processing','Completed','Failed','Archived')),
  submitted_on TEXT,
  processing_started TEXT,
  processing_completed TEXT,
  total_rows INTEGER DEFAULT 0,
  valid_rows INTEGER DEFAULT 0,
  issue_count INTEGER DEFAULT 0,
  critical_issue_count INTEGER DEFAULT 0,
  quality_score REAL,
  error_summary TEXT,
  correlation_id TEXT,
  version_label TEXT,
  created_by INTEGER NOT NULL REFERENCES users(id),
  created_on TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE data_rows (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
  row_number INTEGER NOT NULL,
  customer_id TEXT,
  customer_name TEXT,
  email TEXT,
  phone TEXT,
  country TEXT,
  owner_email TEXT,
  created_date_text TEXT,
  normalized_customer_id TEXT,
  issue_count INTEGER DEFAULT 0,
  is_valid INTEGER DEFAULT 1,
  raw_line TEXT,
  UNIQUE(dataset_id,row_number)
);

CREATE TABLE quality_rules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  rule_code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  dataset_type TEXT NOT NULL DEFAULT 'Customer Master',
  dimension TEXT NOT NULL,
  target_field TEXT NOT NULL,
  rule_type TEXT NOT NULL,
  severity TEXT NOT NULL CHECK(severity IN ('Low','Medium','High','Critical')),
  weight REAL NOT NULL,
  error_message TEXT NOT NULL,
  enabled INTEGER NOT NULL DEFAULT 1,
  evaluation_order INTEGER NOT NULL
);

CREATE TABLE issues (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  issue_number TEXT UNIQUE,
  title TEXT NOT NULL,
  issue_source TEXT NOT NULL CHECK(issue_source IN ('Automatic','Manual')),
  dataset_id INTEGER REFERENCES datasets(id) ON DELETE CASCADE,
  data_row_id INTEGER REFERENCES data_rows(id) ON DELETE CASCADE,
  quality_rule_id INTEGER REFERENCES quality_rules(id),
  unique_issue_key TEXT UNIQUE,
  field_name TEXT,
  current_value TEXT,
  description TEXT,
  severity TEXT NOT NULL CHECK(severity IN ('Low','Medium','High','Critical')),
  status TEXT NOT NULL DEFAULT 'New' CHECK(status IN ('New','Assigned','In Progress','Resolved','Rejected','Closed')),
  assigned_to TEXT,
  due_date TEXT,
  resolution_comment TEXT,
  resolved_on TEXT,
  resolved_by TEXT,
  verified_on TEXT,
  verified_by TEXT,
  sla_breached INTEGER NOT NULL DEFAULT 0,
  first_detected_on TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  closed_on TEXT,
  created_by INTEGER REFERENCES users(id)
);

CREATE TABLE remediation_actions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  issue_id INTEGER NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
  action_type TEXT NOT NULL,
  from_status TEXT,
  to_status TEXT,
  comment TEXT,
  performed_by TEXT NOT NULL,
  performed_on TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE data_owners (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  owner_email TEXT NOT NULL UNIQUE,
  display_name TEXT NOT NULL,
  data_domain TEXT NOT NULL,
  default_team TEXT,
  active INTEGER NOT NULL DEFAULT 1,
  effective_from TEXT,
  effective_to TEXT
);

CREATE TABLE reference_values (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  list_name TEXT NOT NULL,
  code TEXT NOT NULL,
  display_value TEXT NOT NULL,
  normalized_value TEXT NOT NULL,
  active INTEGER NOT NULL DEFAULT 1,
  sort_order INTEGER,
  UNIQUE(list_name,normalized_value)
);

CREATE TABLE duplicate_keys (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  composite_key TEXT NOT NULL UNIQUE,
  dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
  normalized_key TEXT NOT NULL,
  first_data_row_id INTEGER NOT NULL REFERENCES data_rows(id),
  duplicate_flag INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE processing_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_number TEXT UNIQUE,
  dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
  correlation_id TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('Started','Succeeded','Failed')),
  stage TEXT,
  started_on TEXT NOT NULL,
  ended_on TEXT,
  rows_read INTEGER DEFAULT 0,
  rows_created INTEGER DEFAULT 0,
  issues_created INTEGER DEFAULT 0,
  safe_error TEXT,
  technical_error TEXT
);

CREATE INDEX idx_rows_dataset ON data_rows(dataset_id);
CREATE INDEX idx_issues_dataset ON issues(dataset_id);
CREATE INDEX idx_issues_status ON issues(status);
CREATE INDEX idx_issues_due ON issues(due_date);
CREATE INDEX idx_runs_dataset ON processing_runs(dataset_id);
