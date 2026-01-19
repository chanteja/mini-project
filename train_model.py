import os
import pickle
import face_recognition

DATASET_DIR = "dataset"
ENCODINGS_DIR = "encodings"
ENCODINGS_FILE = os.path.join(ENCODINGS_DIR, "face_encodings.pkl")

def train():
    print("🧠 Training started...")

    os.makedirs(ENCODINGS_DIR, exist_ok=True)

    known_encodings = []
    known_ids = []
    known_names = []

    if not os.path.exists(DATASET_DIR):
        print("❌ dataset folder not found!")
        return

    for folder in os.listdir(DATASET_DIR):
        folder_path = os.path.join(DATASET_DIR, folder)

        if not os.path.isdir(folder_path):
            continue

        try:
            student_id, student_name = folder.split("_", 1)
        except:
            print(f"⚠️ Skipping invalid folder: {folder}")
            continue

        for img_name in os.listdir(folder_path):
            img_path = os.path.join(folder_path, img_name)

            image = face_recognition.load_image_file(img_path)
            face_locations = face_recognition.face_locations(image)

            if len(face_locations) == 0:
                print(f"⚠️ No face found in: {img_path}")
                continue

            encoding = face_recognition.face_encodings(image, face_locations)[0]
            known_encodings.append(encoding)
            known_ids.append(int(student_id))
            known_names.append(student_name)

    data = {
        "encodings": known_encodings,
        "ids": known_ids,
        "names": known_names
    }

    with open(ENCODINGS_FILE, "wb") as f:
        pickle.dump(data, f)

    print(f"✅ Training complete! Encodings saved: {ENCODINGS_FILE}")
    print(f"📌 Total faces stored: {len(known_encodings)}")

if __name__ == "__main__":
    train()
