
import mysql.connector
from database.connection import get_connection


try:
    connection = get_connection()

    if connection.is_connected():
        print("SUCCESS: Connected to HR Nexus!")

        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        print("Database:", cursor.fetchone()[0])

        cursor.close()
        connection.close()

except mysql.connector.Error as error:
    print("MYSQL CONNECTION ERROR:")
    print(error)
