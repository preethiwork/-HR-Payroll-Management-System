
import csv
import secrets
from pathlib import Path

from database.connection import get_connection
from authentication.security import hash_password


CREDENTIALS_FILE = Path("employee_initial_credentials.csv")


def main():
    connection = get_connection()
    cursor = connection.cursor()

    created_credentials = []
    skipped_employees = []

    try:
        # Find the Employee role instead of assuming its ID.
        cursor.execute(
            "SELECT role_id FROM roles WHERE role_name = %s",
            ("Employee",)
        )
        role = cursor.fetchone()

        if not role:
            raise RuntimeError("Employee role was not found.")

        employee_role_id = role[0]

        # Get active employees with email addresses.
        cursor.execute(
            """
            SELECT employee_id, employee_code, first_name,
                   last_name, email
            FROM employees
            WHERE employment_status = 'Active'
              AND email IS NOT NULL
              AND TRIM(email) <> ''
            ORDER BY employee_id
            """
        )
        employees = cursor.fetchall()

        if not employees:
            print("No active employees with email addresses found.")
            return

        for employee_id, employee_code, first_name, last_name, email in employees:
            username = email.strip().lower()

            # Skip employees who already have a login.
            cursor.execute(
                "SELECT user_id FROM users WHERE employee_id = %s",
                (employee_id,)
            )
            if cursor.fetchone():
                skipped_employees.append((employee_code, "Login already exists"))
                continue

            # Avoid username conflicts with other accounts.
            cursor.execute(
                "SELECT user_id FROM users WHERE username = %s",
                (username,)
            )
            if cursor.fetchone():
                skipped_employees.append((employee_code, "Username already exists"))
                continue

            temporary_password = secrets.token_urlsafe(16)
            password_hash = hash_password(temporary_password)

            cursor.execute(
                """
                INSERT INTO users
                    (employee_id, role_id, username, password_hash, is_active)
                VALUES (%s, %s, %s, %s, TRUE)
                """,
                (employee_id, employee_role_id, username, password_hash)
            )

            created_credentials.append({
                "employee_code": employee_code,
                "employee_name": f"{first_name} {last_name}",
                "username": username,
                "temporary_password": temporary_password
            })

        connection.commit()

        # Save credentials only after the database commit succeeds.
        if created_credentials:
            with CREDENTIALS_FILE.open(
                "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "employee_code",
                        "employee_name",
                        "username",
                        "temporary_password"
                    ]
                )
                writer.writeheader()
                writer.writerows(created_credentials)

        print("\nEmployee login setup completed.")
        print("Accounts created:", len(created_credentials))
        print("Accounts skipped:", len(skipped_employees))

        if created_credentials:
            print("Temporary credentials saved to:")
            print(CREDENTIALS_FILE.resolve())

        if skipped_employees:
            print("\nSkipped employees:")
            for employee_code, reason in skipped_employees:
                print(f"{employee_code}: {reason}")

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
