import mysql.connector
from config import DB_CONFIG

def db_connect():
    return mysql.connector.connect(**DB_CONFIG)

def ensure_tables():
    conn = db_connect()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id INT PRIMARY KEY,
        student_name VARCHAR(100) NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INT AUTO_INCREMENT PRIMARY KEY,
        student_id INT NOT NULL,
        student_name VARCHAR(100) NOT NULL,
        date DATE NOT NULL,
        in_time TIME NULL,
        out_time TIME NULL,
        status VARCHAR(20) DEFAULT 'PRESENT',
        UNIQUE(student_id, date)
    )
    """)

    conn.commit()
    cur.close()
    conn.close()
