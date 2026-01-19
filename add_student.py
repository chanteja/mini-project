import os
import mysql.connector
from config import DB_CONFIG, DATASET_DIR

def db_connect():
    return mysql.connector.connect(**DB_CONFIG)

def add_student():
    student_id = int(input("Enter Student ID (example: 101): "))
    student_name = input("Enter Student Name: ").strip()

    conn = db_connect()
    cur = conn.cursor()

    cur.execute("INSERT INTO students (student_id, student_name) VALUES (%s, %s)",
                (student_id, student_name))

    conn.commit()
    cur.close()
    conn.close()

    folder_name = f"{student_id}_{student_name}"
    student_folder = os.path.join(DATASET_DIR, folder_name)

    os.makedirs(student_folder, exist_ok=True)

    print("✅ Student added successfully!")
    print(f"📁 Add photos inside: {student_folder}")
    print("👉 Add minimum 3 images (1.jpg, 2.jpg, 3.jpg...)")

if __name__ == "__main__":
    add_student()
