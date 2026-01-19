import cv2
import pickle
import face_recognition
import mysql.connector
from datetime import datetime
import time

from db_config import DB_CONFIG, RTSP_URL

ENCODINGS_FILE = "encodings/face_encodings.pkl"


def db_connect():
    return mysql.connector.connect(**DB_CONFIG)


def ensure_attendance_table():
    conn = db_connect()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            student_name VARCHAR(100) NOT NULL,
            date DATE NOT NULL,
            in_time TIME NULL,
            status VARCHAR(20) DEFAULT 'PRESENT',
            UNIQUE(student_id, date)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def mark_attendance(student_id, student_name):
    conn = db_connect()
    cur = conn.cursor()

    today = datetime.now().date()
    now_time = datetime.now().time().strftime("%H:%M:%S")

    cur.execute("""
        INSERT INTO attendance (student_id, student_name, date, in_time, status)
        VALUES (%s, %s, %s, %s, 'PRESENT')
        ON DUPLICATE KEY UPDATE in_time = in_time
    """, (student_id, student_name, today, now_time))

    conn.commit()
    cur.close()
    conn.close()


def load_encodings():
    with open(ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)

    # data should be dict
    return data["encodings"], data["student_ids"], data["student_names"]


def start_cctv_attendance():
    ensure_attendance_table()

    known_encodings, known_ids, known_names = load_encodings()
    print(f"✅ Loaded {len(known_names)} known faces")

    # RTSP CCTV
    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

    # reduce lag/buffering
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        print("❌ CCTV stream not opened!")
        return

    print("🎥 CCTV Attendance Started!")
    print("👉 Press Q to quit.\n")

    already_marked = set()

    process_every_n_frames = 8  # skip frames
    frame_count = 0

    last_process_time = 0
    process_interval = 1.0  # 1 second ki 1 time recognition

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        frame_count += 1

        # display frame small (smooth)
        display_frame = cv2.resize(frame, (800, 450))

        now = time.time()

        # only process once per interval + frame skipping
        if frame_count % process_every_n_frames == 0 and (now - last_process_time) >= process_interval:
            last_process_time = now

            # smaller frame for recognition
            small = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

            face_locations = face_recognition.face_locations(rgb, model="hog")
            face_encodings = face_recognition.face_encodings(rgb, face_locations)

            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=0.5)

                name = "Unknown"
                sid = None

                if True in matches:
                    idx = matches.index(True)
                    sid = known_ids[idx]
                    name = known_names[idx]

                    if sid not in already_marked:
                        mark_attendance(sid, name)
                        already_marked.add(sid)
                        print(f"✅ Attendance Marked: {sid} - {name}")

                # scale back coordinates to display_frame size
                top *= 4
                right *= 4
                bottom *= 4
                left *= 4

                # scale to 800x450 display
                h, w = frame.shape[:2]
                sx = 800 / w
                sy = 450 / h

                left = int(left * sx)
                right = int(right * sx)
                top = int(top * sy)
                bottom = int(bottom * sy)

                cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                cv2.putText(display_frame, name, (left, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.imshow("CCTV Attendance", display_frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("🛑 CCTV Attendance stopped.")


if __name__ == "__main__":
    start_cctv_attendance()
