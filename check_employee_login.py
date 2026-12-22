
import csv

from database.connection import get_connection
from authentication.security import verify_password

username = "aarthi_b@gmail.com"

with open("employee_initial_credentials.csv", newline="", encoding="utf-8") as file:
    credentials = list(csv.DictReader(file))

account = next(
    (row for row in credentials if row["username"].strip().lower() == username),
    None
)

if not account:
    print("Aarthi's credentials were not found in the CSV.")
    raise SystemExit

connection = get_connection()

try:
    cursor = connection.cursor()
    cursor.execute(
        "SELECT password_hash FROM users WHERE username = %s",
        (username,)
    )
    result = cursor.fetchone()

    if result:
        password = account["temporary_password"]
        print("CSV password length:", len(password))
        print("Password matches database:", verify_password(password, result[0]))
    else:
        print("Account not found in database.")
finally:
    connection.close()
