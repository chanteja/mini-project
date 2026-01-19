import cv2
import os
import time
import mysql.connector
from db_config import DB_CONFIG, RTSP_URL

DATASET_DIR = "dataset"

POSES = [
    ("STRAIGHT", "Look Straight 🙂"),
    ("UP", "Look Up ⬆️"),
    ("DOWN", "Look Down ⬇️"),
    ("LEFT", "Look Left ⬅️"),
    ("RIGHT", "Look Right ➡️"),
]

PHOTOS_PER_POSE = 3

def db_connect():
    return mysql.connector.connect(**DB_CONFIG)

def add_student_to_db(student_id, student_name):
    conn = db_connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO students (student_id, student_name) VALUES (%s, %s) "
        "ON DUPLICATE KEY UPDATE student_name=%s",
        (student_id, student_name, student_name)
    )
    conn.commit()
    cur.close()
    conn.close()

def open_cctv():
    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap

def capture_photos(student_id, student_name):
    folder_name = f"{student_id}_{student_name}"
    save_dir = os.path.join(DATASET_DIR, folder_name)
    os.makedirs(save_dir, exist_ok=True)

    cap = open_cctv()
    if not cap.isOpened():
        print("❌ CCTV stream not opened! Check RTSP URL.")
        return False

    print("\n✅ Camera Connected!")
    print("📸 Capturing 15 photos in 5 poses (3 each).")
    print("👉 Press Q to stop anytime.\n")

    for pose_code, pose_text in POSES:
        print(f"\n➡️ Pose: {pose_text}")
        time.sleep(1)

        count = 0
        while count < PHOTOS_PER_POSE:
            ret, frame = cap.read()
            if not ret:
                continue

            frame_show = frame.copy()
            cv2.putText(frame_show, f"{pose_text}", (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(frame_show, f"Photo {count+1}/{PHOTOS_PER_POSE}", (20, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            cv2.imshow("CCTV Capture - Press Q to stop", frame_show)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                cap.release()
                cv2.destroyAllWindows()
                print("🛑 Capture stopped by user.")
                return False

            filename = os.path.join(save_dir, f"{pose_code}_{count+1}.jpg")
            cv2.imwrite(filename, frame)
            print(f"✅ Saved: {filename}")
            count += 1
            time.sleep(0.8)

    cap.release()
    cv2.destroyAllWindows()
    print(f"\n🎉 Student photos saved in: {save_dir}")
    return True

def main():
    print("\n=============================")
    print("👤 ADD STUDENT (CCTV ONLY)")
    print("=============================")

    os.makedirs(DATASET_DIR, exist_ok=True)

    while True:
        try:
            student_id = int(input("Enter Student ID (example: 101): "))
        except:
            print("❌ Student ID must be number!")
            continue

        student_name = input("Enter Student Name: ").strip()
        if not student_name:
            print("❌ Name cannot be empty!")
            continue

        ok = capture_photos(student_id, student_name)
        if ok:
            add_student_to_db(student_id, student_name)
            print("✅ Student saved to database!")

        again = input("\nAdd another student? (y/n): ").strip().lower()
        if again != "y":
            print("👋 Exiting Add Student.")
            break

if __name__ == "__main__":
    main()
