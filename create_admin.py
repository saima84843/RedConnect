# create_admin.py — notun admin banao ba purono admin-er password badlao
from getpass import getpass
from werkzeug.security import generate_password_hash
from database import init_db, get_db_connection

init_db()
email = input("Admin email: ").strip()
name = input("Admin name: ").strip() or "Admin"
password = getpass("Password (min 8 characters): ")
if len(password) < 8:
    raise SystemExit("Password too short!")

conn = get_db_connection()
user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
if user:
    conn.execute("UPDATE users SET password = ?, is_admin = 1 WHERE id = ?",
                 (generate_password_hash(password), user["id"]))
    print("Existing user is now admin, password updated.")
else:
    conn.execute("INSERT INTO users (name, email, password, is_admin) VALUES (?, ?, ?, 1)",
                 (name, email, generate_password_hash(password)))
    print("New admin created.")
conn.commit()
conn.close()
