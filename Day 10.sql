-- Check MySQL version
SELECT VERSION();

-- Display available databases
SHOW DATABASES;

CREATE DATABASE hr_nexus
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE hr_nexus;

SHOW DATABASES;

USE hr_nexus;

-- 1. Roles
CREATE TABLE roles (
    role_id INT AUTO_INCREMENT PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Departments
CREATE TABLE departments (
    department_id INT AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Employees
CREATE TABLE employees (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_code VARCHAR(30) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(20),
    department_id INT,
    job_title VARCHAR(100),
    date_of_joining DATE,
    employment_status ENUM(
        'Active', 'Inactive', 'On Leave', 'Terminated'
    ) DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_employee_department
        FOREIGN KEY (department_id)
        REFERENCES departments(department_id)
);

-- 4. Application users
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT UNIQUE,
    role_id INT NOT NULL,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    last_login DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_employee
        FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id),
    CONSTRAINT fk_user_role
        FOREIGN KEY (role_id)
        REFERENCES roles(role_id)
);

-- 5. Insert initial roles
INSERT INTO roles (role_name, description)
VALUES
('Administrator', 'Full access to HR Nexus'),
('HR Manager', 'Manage HR operations'),
('Employee', 'Employee self-service access');

-- Verify tables
SHOW TABLES;
USE hr_nexus;

DESCRIBE roles;
DESCRIBE departments;
DESCRIBE employees;
DESCRIBE users;

USE hr_nexus;

SELECT
    u.user_id,
    u.username,
    r.role_name,
    u.is_active,
    u.created_at
FROM users u
JOIN roles r ON u.role_id = r.role_id;


USE hr_nexus;

ALTER TABLE employees
ADD COLUMN date_of_birth DATE NULL AFTER last_name,
ADD COLUMN gender ENUM(
    'Male',
    'Female',
    'Other',
    'Prefer not to say'
) NULL AFTER date_of_birth,
ADD COLUMN address TEXT NULL AFTER phone,
ADD COLUMN emergency_contact_name VARCHAR(150) NULL AFTER address,
ADD COLUMN emergency_contact_phone VARCHAR(20) NULL AFTER emergency_contact_name;

DESCRIBE employees;

USE hr_nexus;

-- 1. Add department prefix
ALTER TABLE departments
ADD COLUMN department_code VARCHAR(10) NULL UNIQUE;

-- 2. Create location configuration
CREATE TABLE locations (
    location_id INT AUTO_INCREMENT PRIMARY KEY,
    location_name VARCHAR(100) NOT NULL UNIQUE,
    location_code VARCHAR(10) NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Add location reference to employees
ALTER TABLE employees
ADD COLUMN location_id INT NULL,
ADD CONSTRAINT fk_employee_location
    FOREIGN KEY (location_id)
    REFERENCES locations(location_id);

-- 4. Create one global employee sequence
CREATE TABLE employee_code_sequence (
    sequence_id TINYINT PRIMARY KEY,
    next_sequence_number BIGINT UNSIGNED NOT NULL
);

-- 5. Initialise the sequence
INSERT INTO employee_code_sequence
    (sequence_id, next_sequence_number)
VALUES
    (1, 1);

-- 6. Verify
SHOW TABLES;

DESCRIBE departments;
DESCRIBE locations;
DESCRIBE employees;
DESCRIBE employee_code_sequence;

USE hr_nexus;

ALTER TABLE departments
ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE;

DESCRIBE departments;

USE hr_nexus;

SELECT
    employee_id,
    employee_code,
    first_name,
    last_name,
    department_id,
    location_id
FROM employees
WHERE employee_code = 'ENG-BLR-0008';
SHOW TABLES LIKE '%attendance%';

USE hr_nexus;

CREATE TABLE attendance (
    attendance_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    check_in_time TIME NULL,
    check_out_time TIME NULL,
    attendance_status ENUM(
        'Present',
        'Absent',
        'Half Day',
        'On Leave'
    ) NOT NULL DEFAULT 'Present',
    remarks VARCHAR(500) NULL,
    recorded_by INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_attendance_employee
        FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id),

    CONSTRAINT fk_attendance_recorder
        FOREIGN KEY (recorded_by)
        REFERENCES users(user_id),

    CONSTRAINT uq_employee_attendance_date
        UNIQUE (employee_id, attendance_date)
);
describe attendance;

USE hr_nexus;

SELECT
    u.user_id,
    u.username,
    r.role_name,
    u.is_active
FROM users u
JOIN roles r ON u.role_id = r.role_id
WHERE r.role_name = 'Employee';

SELECT
    r.role_id,
    r.role_name,
    COUNT(u.user_id) AS total_users
FROM roles r
LEFT JOIN users u ON u.role_id = r.role_id
GROUP BY r.role_id, r.role_name;

DESCRIBE users;

SELECT
    employee_id,
    employee_code,
    first_name,
    last_name,
    email
FROM employees
WHERE first_name = 'Sruthi'
  AND last_name = 'H';
  
  USE hr_nexus;

ALTER TABLE users
ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT FALSE;

SELECT user_id, username
FROM users
WHERE employee_id = 2;


USE hr_nexus;

UPDATE users u
JOIN roles r ON r.role_id = u.role_id
SET u.must_change_password = TRUE
WHERE r.role_name = 'Employee';

SELECT
    username,
    must_change_password
FROM users u
JOIN roles r ON r.role_id = u.role_id
WHERE r.role_name = 'Employee';

USE hr_nexus;

SELECT
    user_id,
    employee_id,
    username,
    role_id,
    is_active,
    must_change_password
FROM users
WHERE username = 'aarthi_b@gmail.com';


USE hr_nexus;

CREATE TABLE IF NOT EXISTS leave_types (
    leave_type_id INT AUTO_INCREMENT PRIMARY KEY,
    leave_type_code VARCHAR(20) NOT NULL UNIQUE,
    leave_type_name VARCHAR(100) NOT NULL,
    annual_entitlement_days DECIMAL(5,2) NOT NULL DEFAULT 0,
    is_paid BOOLEAN NOT NULL DEFAULT TRUE,
    carry_forward_policy ENUM(
        'Configurable',
        'Not Allowed',
        'All Unused',
        'Capped'
    ) NOT NULL DEFAULT 'Configurable',
    max_carry_forward_days DECIMAL(5,2) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);


USE hr_nexus;

CREATE TABLE IF NOT EXISTS leave_types (
    leave_type_id INT AUTO_INCREMENT PRIMARY KEY,
    leave_type_code VARCHAR(20) NOT NULL UNIQUE,
    leave_type_name VARCHAR(100) NOT NULL,
    annual_entitlement_days DECIMAL(5,2) NOT NULL DEFAULT 0,
    is_paid BOOLEAN NOT NULL DEFAULT TRUE,
    carry_forward_policy ENUM(
        'Configurable',
        'Not Allowed',
        'All Unused',
        'Capped'
    ) NOT NULL DEFAULT 'Configurable',
    max_carry_forward_days DECIMAL(5,2) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);

INSERT INTO leave_types (
    leave_type_code,
    leave_type_name,
    annual_entitlement_days,
    is_paid,
    carry_forward_policy
)
VALUES
    ('CASUAL', 'Casual Leave', 12, TRUE, 'Configurable'),
    ('SICK', 'Sick Leave', 12, TRUE, 'Configurable'),
    ('EARNED', 'Earned / Privilege Leave', 15, TRUE, 'Configurable'),
    ('UNPAID', 'Unpaid Leave', 0, FALSE, 'Not Allowed');


SELECT * FROM leave_types ORDER BY leave_type_id;


USE hr_nexus;

CREATE TABLE IF NOT EXISTS leave_requests (
    leave_request_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    leave_type_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_days DECIMAL(5,2) NOT NULL,
    reason TEXT NOT NULL,
    request_status ENUM(
        'Pending',
        'Approved',
        'Rejected',
        'Cancelled'
    ) NOT NULL DEFAULT 'Pending',
    approved_by INT NULL,
    approved_at DATETIME NULL,
    approval_remarks TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_leave_request_employee
        FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id),

    CONSTRAINT fk_leave_request_type
        FOREIGN KEY (leave_type_id)
        REFERENCES leave_types(leave_type_id),

    CONSTRAINT fk_leave_request_approver
        FOREIGN KEY (approved_by)
        REFERENCES users(user_id),

    CONSTRAINT chk_leave_dates
        CHECK (end_date >= start_date),

    CONSTRAINT chk_leave_total_days
        CHECK (total_days > 0)
);


USE hr_nexus;

CREATE TABLE IF NOT EXISTS employee_leave_balances (
    leave_balance_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    leave_type_id INT NOT NULL,
    leave_year YEAR NOT NULL,
    opening_balance DECIMAL(5,2) NOT NULL DEFAULT 0,
    annual_entitlement DECIMAL(5,2) NOT NULL DEFAULT 0,
    carried_forward_days DECIMAL(5,2) NOT NULL DEFAULT 0,
    used_days DECIMAL(5,2) NOT NULL DEFAULT 0,
    pending_days DECIMAL(5,2) NOT NULL DEFAULT 0,
    available_balance DECIMAL(5,2) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_leave_balance_employee
        FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id),

    CONSTRAINT fk_leave_balance_type
        FOREIGN KEY (leave_type_id)
        REFERENCES leave_types(leave_type_id),

    CONSTRAINT uq_employee_leave_year
        UNIQUE (employee_id, leave_type_id, leave_year)
);

SHOW TABLES LIKE '%leave%';


USE hr_nexus;

CREATE TABLE IF NOT EXISTS salary_components (
    component_id INT AUTO_INCREMENT PRIMARY KEY,
    component_code VARCHAR(30) NOT NULL UNIQUE,
    component_name VARCHAR(100) NOT NULL,

    component_type ENUM(
        'Earning',
        'Deduction',
        'Employer Contribution'
    ) NOT NULL,

    calculation_type ENUM(
        'Fixed',
        'Percentage',
        'Formula'
    ) NOT NULL DEFAULT 'Fixed',

    default_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
    percentage_value DECIMAL(7,4) NULL,
    calculation_base VARCHAR(50) NULL,

    is_taxable BOOLEAN NOT NULL DEFAULT TRUE,
    is_statutory BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    display_order INT NOT NULL DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);


USE hr_nexus;

CREATE TABLE IF NOT EXISTS employee_salary_structures (
    salary_structure_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    effective_from DATE NOT NULL,
    effective_to DATE NULL,

    pay_frequency ENUM('Monthly') NOT NULL DEFAULT 'Monthly',

    currency_code CHAR(3) NOT NULL DEFAULT 'INR',

    structure_status ENUM(
        'Draft',
        'Active',
        'Inactive'
    ) NOT NULL DEFAULT 'Draft',

    created_by INT NOT NULL,
    approved_by INT NULL,
    approved_at DATETIME NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_salary_structure_employee
        FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id),

    CONSTRAINT fk_salary_structure_creator
        FOREIGN KEY (created_by)
        REFERENCES users(user_id),

    CONSTRAINT fk_salary_structure_approver
        FOREIGN KEY (approved_by)
        REFERENCES users(user_id),

    CONSTRAINT chk_salary_structure_dates
        CHECK (effective_to IS NULL OR effective_to >= effective_from),

    INDEX idx_salary_employee_dates (employee_id, effective_from)
);


USE hr_nexus;

CREATE TABLE IF NOT EXISTS employee_salary_components (
    salary_component_assignment_id INT AUTO_INCREMENT PRIMARY KEY,

    salary_structure_id INT NOT NULL,
    component_id INT NOT NULL,

    amount DECIMAL(12,2) NOT NULL DEFAULT 0,
    percentage_value DECIMAL(7,4) NULL,
    calculation_base_amount DECIMAL(12,2) NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_employee_salary_structure
        FOREIGN KEY (salary_structure_id)
        REFERENCES employee_salary_structures(salary_structure_id),

    CONSTRAINT fk_employee_salary_component
        FOREIGN KEY (component_id)
        REFERENCES salary_components(component_id),

    CONSTRAINT uq_salary_structure_component
        UNIQUE (salary_structure_id, component_id),

    CONSTRAINT chk_salary_component_amount
        CHECK (amount >= 0)
);


USE hr_nexus;

CREATE TABLE IF NOT EXISTS payroll_runs (
    payroll_run_id INT AUTO_INCREMENT PRIMARY KEY,

    payroll_month TINYINT UNSIGNED NOT NULL,
    payroll_year YEAR NOT NULL,

    run_name VARCHAR(100) NULL,

    run_status ENUM(
        'Draft',
        'Calculated',
        'Pending Approval',
        'Approved',
        'Processed',
        'Cancelled'
    ) NOT NULL DEFAULT 'Draft',

    created_by INT NOT NULL,
    approved_by INT NULL,
    approved_at DATETIME NULL,
    processed_at DATETIME NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_payroll_run_creator
        FOREIGN KEY (created_by)
        REFERENCES users(user_id),

    CONSTRAINT fk_payroll_run_approver
        FOREIGN KEY (approved_by)
        REFERENCES users(user_id),

    CONSTRAINT chk_payroll_month
        CHECK (payroll_month BETWEEN 1 AND 12),

    CONSTRAINT uq_payroll_period
        UNIQUE (payroll_month, payroll_year)
);


USE hr_nexus;


USE hr_nexus;

CREATE TABLE IF NOT EXISTS payroll_component_details (
    payroll_component_detail_id INT AUTO_INCREMENT PRIMARY KEY,

    payroll_detail_id INT NOT NULL,
    component_id INT NOT NULL,

    component_name VARCHAR(100) NOT NULL,
    component_type ENUM(
        'Earning',
        'Deduction',
        'Employer Contribution'
    ) NOT NULL,

    amount DECIMAL(12,2) NOT NULL DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_payroll_component_detail
        FOREIGN KEY (payroll_detail_id)
        REFERENCES payroll_details(payroll_detail_id),

    CONSTRAINT fk_payroll_component
        FOREIGN KEY (component_id)
        REFERENCES salary_components(component_id),

    CONSTRAINT chk_payroll_component_amount
        CHECK (amount >= 0),

    INDEX idx_payroll_component_detail (payroll_detail_id)
);

USE hr_nexus;

SHOW TABLES LIKE '%salary%';
SHOW TABLES LIKE '%payroll%';

SHOW CREATE TABLE payroll_component_details;


USE hr_nexus;

CREATE TABLE IF NOT EXISTS salary_structure_templates (
    template_id INT AUTO_INCREMENT PRIMARY KEY,
    template_code VARCHAR(30) NOT NULL UNIQUE,
    template_name VARCHAR(100) NOT NULL,
    description VARCHAR(500) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_salary_template_creator
        FOREIGN KEY (created_by) REFERENCES users(user_id)
);


USE hr_nexus;

CREATE TABLE IF NOT EXISTS salary_template_components (
    template_component_id INT AUTO_INCREMENT PRIMARY KEY,
    template_id INT NOT NULL,
    component_id INT NOT NULL,
    percentage_of_gross DECIMAL(7,4) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_template_component_template
        FOREIGN KEY (template_id)
        REFERENCES salary_structure_templates(template_id),

    CONSTRAINT fk_template_component_component
        FOREIGN KEY (component_id)
        REFERENCES salary_components(component_id),

    CONSTRAINT uq_template_component
        UNIQUE (template_id, component_id),

    CONSTRAINT chk_template_percentage
        CHECK (percentage_of_gross >= 0 AND percentage_of_gross <= 100)
);


USE hr_nexus;

SHOW TABLES LIKE 'salary_structure%';

DESCRIBE employee_salary_structures;

USE hr_nexus;

ALTER TABLE employee_salary_structures
ADD COLUMN template_id INT NULL,
ADD COLUMN gross_salary DECIMAL(12,2) NOT NULL DEFAULT 0,
ADD CONSTRAINT fk_employee_salary_template
    FOREIGN KEY (template_id)
    REFERENCES salary_structure_templates(template_id);
    
    DESCRIBE employee_salary_structures;

SHOW TABLES LIKE 'salary_template%';

USE hr_nexus;

UPDATE salary_components
SET calculation_type = 'Percentage',
    default_amount = 0,
    percentage_value = 50,
    calculation_base = 'Gross Salary',
    is_active = TRUE,
    display_order = 1
WHERE component_code = 'BASIC';

UPDATE salary_components
SET calculation_type = 'Percentage',
    default_amount = 0,
    percentage_value = 20,
    calculation_base = 'Gross Salary',
    is_active = TRUE,
    display_order = 2
WHERE component_code = 'HRA';

UPDATE salary_components
SET calculation_type = 'Percentage',
    default_amount = 0,
    percentage_value = 25,
    calculation_base = 'Gross Salary',
    is_active = TRUE,
    display_order = 3
WHERE component_code = 'SPECIAL';

UPDATE salary_components
SET calculation_type = 'Percentage',
    default_amount = 0,
    percentage_value = 5,
    calculation_base = 'Gross Salary',
    is_active = TRUE,
    display_order = 4
WHERE component_code = 'OTHER';


ALTER TABLE employee_salary_structures
    ADD COLUMN approval_status ENUM('Pending', 'Approved', 'Rejected')
        NOT NULL DEFAULT 'Pending',
    ADD COLUMN reviewed_by INT NULL,
    ADD COLUMN reviewed_at DATETIME NULL,
    ADD COLUMN review_remarks TEXT NULL,
    ADD CONSTRAINT fk_salary_structure_reviewed_by
        FOREIGN KEY (reviewed_by) REFERENCES users(user_id);

UPDATE employee_salary_structures
SET approval_status = 'Approved'
WHERE structure_status = 'Active';

UPDATE employee_salary_structures
SET approval_status = 'Pending'
WHERE structure_status = 'Draft';

SHOW COLUMNS FROM employee_salary_structures;
set sql_safe_updates=0;

UPDATE employee_salary_structures
SET approval_status = 'Approved'
WHERE structure_status = 'Active';

UPDATE employee_salary_structures
SET approval_status = 'Pending'
WHERE structure_status = 'Draft';

USE hr_nexus;

SELECT
    u.user_id,
    u.username,
    u.is_active,
    e.first_name,
    e.last_name,
    r.role_name
FROM users u
JOIN roles r ON u.role_id = r.role_id
LEFT JOIN employees e ON u.employee_id = e.employee_id
WHERE r.role_name = 'HR Manager';

USE hr_nexus;

SELECT role_id, role_name
FROM roles
ORDER BY role_id;

USE hr_nexus;

SELECT
    e.employee_id,
    e.first_name,
    e.last_name,
    u.user_id,
    u.username,
    u.is_active,
    r.role_name
FROM employees e
LEFT JOIN users u ON u.employee_id = e.employee_id
LEFT JOIN roles r ON r.role_id = u.role_id
WHERE CONCAT(e.first_name, ' ', e.last_name)
      IN ('Sruthi H', 'Jyothi D');
      
      
      USE hr_nexus;

UPDATE users
SET role_id = 2
WHERE user_id IN (7, 2);


SELECT
    u.user_id,
    u.username,
    u.is_active,
    r.role_name
FROM users u
JOIN roles r ON r.role_id = u.role_id
WHERE u.user_id IN (7, 2);


USE hr_nexus;

SELECT
    TABLE_NAME,
    COLUMN_NAME,
    COLUMN_TYPE,
    IS_NULLABLE,
    COLUMN_DEFAULT
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'hr_nexus'
AND TABLE_NAME IN (
    'payroll_runs',
    'payroll_details',
    'payroll_component_details',
    'employee_salary_structures',
    'employee_salary_components',
    'attendance',
    'leave_requests'
)
ORDER BY TABLE_NAME, ORDINAL_POSITION;

SHOW COLUMNS FROM payroll_runs
LIKE 'run_status';

SHOW COLUMNS FROM payroll_details
LIKE 'payment_status';

SHOW CREATE TABLE payroll_component_details;

USE hr_nexus;



SELECT
    leave_type_id,
    leave_type_name,
    is_paid,
    is_active
FROM leave_types
ORDER BY leave_type_id;

USE hr_nexus;

-- Add audit details for payroll review and rejection.
ALTER TABLE payroll_runs
    MODIFY COLUMN run_status ENUM(
        'Draft',
        'Calculated',
        'Pending Approval',
        'Approved',
        'Rejected',
        'Processed',
        'Cancelled'
    ) NOT NULL DEFAULT 'Draft',
    ADD COLUMN reviewed_by INT NULL,
    ADD COLUMN reviewed_at DATETIME NULL,
    ADD COLUMN review_remarks TEXT NULL,
    ADD CONSTRAINT fk_payroll_runs_reviewed_by
        FOREIGN KEY (reviewed_by) REFERENCES users(user_id);
        
        
        USE hr_nexus;

SHOW COLUMNS FROM payroll_runs
WHERE Field IN (
    'run_status',
    'reviewed_by',
    'reviewed_at',
    'review_remarks'
);

USE hr_nexus;

-- Add audit details for payroll review and rejection.
ALTER TABLE payroll_runs
    MODIFY COLUMN run_status ENUM(
        'Draft',
        'Calculated',
        'Pending Approval',
        'Approved',
        'Rejected',
        'Processed',
        'Cancelled'
    ) NOT NULL DEFAULT 'Draft',
    ADD COLUMN reviewed_by INT NULL,
    ADD COLUMN reviewed_at DATETIME NULL,
    ADD COLUMN review_remarks TEXT NULL,
    ADD CONSTRAINT fk_payroll_runs_reviewed_by
        FOREIGN KEY (reviewed_by) REFERENCES users(user_id);

USE hr_nexus;

SHOW CREATE TABLE payroll_runs;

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
  
  -- Check available databases
SHOW DATABASES;
USE hr_nexus;

SHOW TABLES;

-- ============================================
-- HR NEXUS DATABASE VERIFICATION
-- ============================================

-- 1. Check MySQL Server version
SELECT VERSION() AS mysql_version;

-- 2. Display all available databases
SHOW DATABASES;

-- 3. Select the HR database
USE hr_nexus;

-- 4. Display all tables
SHOW TABLES;

-- 5. Count the total number of tables
SELECT COUNT(*) AS total_tables
FROM information_schema.tables
WHERE table_schema = 'hr_nexus';

-- 6. Display table names and storage engines
SELECT
    TABLE_NAME,
    ENGINE,
    TABLE_ROWS
FROM information_schema.tables
WHERE TABLE_SCHEMA = 'hr_nexus';

-- 7. Display columns of every table
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    COLUMN_TYPE,
    IS_NULLABLE,
    COLUMN_KEY
FROM information_schema.columns
WHERE TABLE_SCHEMA = 'hr_nexus'
ORDER BY TABLE_NAME, ORDINAL_POSITION;

-- 8. Check database size
SELECT
    ROUND(SUM(DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024, 2)
    AS database_size_MB
FROM information_schema.tables
WHERE TABLE_SCHEMA = 'hr_nexus';

-- 9. Check current database
SELECT DATABASE() AS selected_database;

-- ============================================
-- END OF VERIFICATION
-- ============================================



