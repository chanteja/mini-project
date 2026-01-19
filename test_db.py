import mysql.connector
from db_config import DB_CONFIG

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    print("✅ DB Connected Successfully!")
    cur = conn.cursor()
    cur.execute("SELECT DATABASE();")
    print("DB:", cur.fetchone())
    cur.close()
    conn.close()
except Exception as e:
    print("❌ DB Error:", e)
