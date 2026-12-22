USE hr_nexus;

SHOW CREATE TABLE payroll_runs;

USE hr_nexus;

SHOW COLUMNS FROM payroll_runs
WHERE Field IN (
    'run_status',
    'reviewed_by',
    'reviewed_at',
    'review_remarks'
);

USE hr_nexus;

SELECT COLUMN_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'hr_nexus'
  AND TABLE_NAME = 'payroll_runs'
  AND COLUMN_NAME = 'run_status';

SELECT
    CONSTRAINT_NAME,
    COLUMN_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'hr_nexus'
  AND TABLE_NAME = 'payroll_runs'
  AND COLUMN_NAME = 'reviewed_by';