import cv2
import pickle
import face_recognition
import mysql.connector
from datetime import datetime
from db_config import DB_CONFIG, RTSP_URL

ENCODINGS_FILE = "encodings/face_encodings.pkl"


def db_connect():
    return mysql.connector.connect(**DB_CONFIG)


def mark_attendance(student_id, student_name):
    conn = db_connect()
    cur = conn.cursor()

    today = datetime.now().date()
    now_time = datetime.now().time().strftime("%H:%M:%S")

    cur.execute(
        """
        INSERT INTO attendance (student_id, student_name, date, in_time, status)
        VALUES (%s, %s, %s, %s, 'PRESENT')
        ON DUPLICATE KEY UPDATE in_time = in_time
        """,
        (student_id, student_name, today, now_time),
    )

    conn.commit()
    cur.close()
    conn.close()


def load_encodings():
    with open(ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)

    return data["encodings"], data["student_ids"], data["student_names"]


def start_cctv_attendance():
    known_encodings, known_ids, known_names = load_encodings()
    print(f"✅ Loaded {len(known_names)} known faces")

    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
    if not cap.isOpened():
        print("❌ CCTV stream not opened!")
        return

    print("🎥 CCTV Attendance Started!")
    print("👉 Press Q to quit.\n")

    already_marked = set()

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        # 🔥 reduce lag
        frame = cv2.resize(frame, (640, 360))

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb, model="hog")
        face_encodings = face_recognition.face_encodings(rgb, face_locations)

        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):

            matches = face_recognition.compare_faces(known_encodings, face_encoding, tolerance=0.5)
            name = "Unknown"
            sid = None

            if True in matches:
                match_index = matches.index(True)
                sid = known_ids[match_index]
                name = known_names[match_index]

                if sid not in already_marked:
                    mark_attendance(sid, name)
                    already_marked.add(sid)
                    print(f"✅ Attendance Marked: {sid} - {name}")

            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
            cv2.putText(frame, f"{name}", (left, top - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.imshow("CCTV Attendance", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("🛑 CCTV Attendance stopped.")


if __name__ == "__main__":
    start_cctv_attendance()
