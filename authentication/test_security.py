
from authentication.security import hash_password, verify_password

password = "TestPassword@123"

stored_hash = hash_password(password)

print("Password hash generated:", bool(stored_hash))
print("Correct password:", verify_password(password, stored_hash))
print("Incorrect password:", verify_password("WrongPassword", stored_hash))
