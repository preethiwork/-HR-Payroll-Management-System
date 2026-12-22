
from database.connection import get_connection
from authentication.security import hash_password
import getpass


username = input("Enter administrator username: ").strip()
password = getpass.getpass("Enter administrator password: ")

if not username or not password:
    raise ValueError("Username and password are required.")

connection = get_connection()
cursor = connection.cursor()

try:
    cursor.execute(
        "SELECT role_id FROM roles WHERE role_name = %s",
        ("Administrator",)
    )

    role = cursor.fetchone()

    if not role:
        raise ValueError("Administrator role not found.")

    cursor.execute(
        "SELECT user_id FROM users WHERE username = %s",
        (username,)
    )

    if cursor.fetchone():
        raise ValueError("Username already exists.")

    cursor.execute(
        """
        INSERT INTO users (employee_id, role_id, username, password_hash)
        VALUES (%s, %s, %s, %s)
        """,
        (None, role[0], username, hash_password(password))
    )

    connection.commit()
    print("Administrator account created successfully!")

except Exception:
    connection.rollback()
    raise

finally:
    cursor.close()
    connection.close()
