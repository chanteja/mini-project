import cv2
import os
import time
import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "attendance_user",
    "password": "attend123",
    "database": "ai_attendance"
}

DATASET_DIR = "dataset"

POSE_STEPS = [
    ("LOOK UP ⬆️", "up"),
    ("LOOK DOWN ⬇️", "down"),
    ("LOOK LEFT ⬅️", "left"),
    ("LOOK RIGHT ➡️", "right"),
    ("LOOK FRONT 🙂", "front")
]

IMAGES_PER_POSE = 4   # each pose ki 4 photos
DELAY_BETWEEN_SHOTS = 0.7  # seconds


def ensure_tables():
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id INT PRIMARY KEY,
        student_name VARCHAR(100) NOT NULL
    )
    """)

    conn.commit()
    cur.close()
    conn.close()


def clean_name(name: str):
    # spaces, dots remove -> folder safe
    name = name.strip().replace(" ", "_").replace(".", "_")
    return name


def add_student_db(student_id, student_name):
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    cur.execute("SELECT student_id FROM students WHERE student_id=%s", (student_id,))
    row = cur.fetchone()

    if row:
        # already exists -> update name
        cur.execute("UPDATE students SET student_name=%s WHERE student_id=%s",
                    (student_name, student_id))
    else:
        cur.execute("INSERT INTO students (student_id, student_name) VALUES (%s, %s)",
                    (student_id, student_name))

    conn.commit()
    cur.close()
    conn.close()


def capture_student_photos(student_id, student_name):
    student_name_clean = clean_name(student_name)
    folder_name = f"{student_id}_{student_name_clean}"
    save_dir = os.path.join(DATASET_DIR, folder_name)
    os.makedirs(save_dir, exist_ok=True)

    cap = cv2.VideoCapture(0)  # C200 webcam mostly works here
    if not cap.isOpened():
        print("❌ Camera open avvatledu. Check webcam connection!")
        return False

    print("\n📸 Webcam started!")
    print("👉 Instructions follow cheyyi. ESC press chesthe cancel.\n")

    for step_index, (instruction, pose_name) in enumerate(POSE_STEPS, start=1):
        print(f"➡️ Step {step_index}/{len(POSE_STEPS)} : {instruction}")

        # small wait for user to adjust
        start_wait = time.time()
        while time.time() - start_wait < 2:
            ret, frame = cap.read()
            if not ret:
                continue

            text = f"{instruction} (Get Ready...)"
            cv2.putText(frame, text, (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

            cv2.imshow("Add Student - Capture", frame)

            key = cv2.waitKey(1)
            if key == 27:  # ESC
                cap.release()
                cv2.destroyAllWindows()
                print("❌ Cancelled by user.")
                return False

        # capture multiple images
        for img_no in range(1, IMAGES_PER_POSE + 1):
            ret, frame = cap.read()
            if not ret:
                continue

            filename = f"{pose_name}_{img_no:02d}.jpg"
            filepath = os.path.join(save_dir, filename)

            cv2.putText(frame, f"{instruction}", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(frame, f"Capturing {img_no}/{IMAGES_PER_POSE}", (30, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)

            cv2.imshow("Add Student - Capture", frame)
            cv2.imwrite(filepath, frame)

            time.sleep(DELAY_BETWEEN_SHOTS)

            key = cv2.waitKey(1)
            if key == 27:
                cap.release()
                cv2.destroyAllWindows()
                print("❌ Cancelled by user.")
                return False

    cap.release()
    cv2.destroyAllWindows()

    print(f"\n✅ Photos saved in: {save_dir}")
    return True


def main():
    ensure_tables()
    os.makedirs(DATASET_DIR, exist_ok=True)

    while True:
        print("\n==============================")
        print("👤 ADD STUDENT (Webcam Capture)")
        print("==============================")

        student_id = input("Enter Student ID (example: 101): ").strip()
        if not student_id.isdigit():
            print("❌ Student ID must be number!")
            continue

        student_id = int(student_id)
        student_name = input("Enter Student Name: ").strip()
        if not student_name:
            print("❌ Name empty undakudadhu!")
            continue

        print("\n📌 Student Details:")
        print("ID :", student_id)
        print("Name:", student_name)

        confirm = input("Start photo capture? (y/n): ").strip().lower()
        if confirm != "y":
            print("❌ Skipped capture.")
            continue

        ok = capture_student_photos(student_id, student_name)
        if ok:
            add_student_db(student_id, student_name)
            print("✅ Student saved to database!")

        nxt = input("\nAdd another student? (y/n): ").strip().lower()
        if nxt != "y":
            print("👋 Exiting Add Student.")
            break


if __name__ == "__main__":
    main()
